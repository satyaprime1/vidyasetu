"""Managed SQLite backup lifecycle, SHA-256 verification, and retention service."""

import hashlib
import hmac
import logging
import os
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from config import Config
from database import db_session, db_transaction

logger = logging.getLogger(__name__)
_BACKUP_LOCK = threading.Lock()
_SAFE_BACKUP_ID_RE = re.compile(r"^dbkp_[a-f0-9]{12,64}$")


def _compute_file_sha256(file_path):
    hasher = hashlib.sha256()
    with open(file_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _resolve_safe_backup_path(backup_dir, file_name):
    """Prevent directory traversal and arbitrary path injection."""
    if (
        not isinstance(file_name, str)
        or not file_name
        or "/" in file_name
        or "\\" in file_name
        or ".." in file_name
    ):
        raise ValueError("Unsafe backup file name")
    base = Path(backup_dir).resolve()
    target = (base / file_name).resolve()
    if target.parent != base:
        raise ValueError("Backup path escapes configured backup directory")
    return target


def _parse_iso(ts):
    normalized = ts.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def create_managed_backup(db_path, backup_dir=None):
    """Create an atomic, SQLite-safe hot backup with SHA-256 verification."""
    target_dir = Path(backup_dir or Config.MANAGED_BACKUP_DIR).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    backup_id = f"dbkp_{uuid.uuid4().hex}"
    file_name = f"{backup_id}.sqlite"
    final_path = _resolve_safe_backup_path(target_dir, file_name)
    tmp_path = target_dir / f".{backup_id}.tmp"
    created_at = datetime.now(timezone.utc).isoformat()

    with _BACKUP_LOCK:
        if final_path.exists():
            raise FileExistsError(f"Backup file already exists: {file_name}")

        src_conn = sqlite3.connect(db_path, timeout=30.0)
        dst_conn = sqlite3.connect(str(tmp_path))
        try:
            src_conn.backup(dst_conn)
            ic_row = dst_conn.execute("PRAGMA integrity_check(1);").fetchone()
            if not ic_row or str(ic_row[0]).lower() != "ok":
                raise RuntimeError("Backup SQLite integrity_check failed")
        except Exception:
            dst_conn.close()
            src_conn.close()
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise
        else:
            dst_conn.close()
            src_conn.close()

        try:
            checksum = _compute_file_sha256(tmp_path)
            size_bytes = tmp_path.stat().st_size
            os.replace(tmp_path, final_path)
            try:
                os.chmod(final_path, 0o600)
            except OSError:
                pass
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                """
                INSERT INTO managed_backups (
                    backup_id, file_name, file_path, file_size_bytes,
                    checksum_sha256, schema_version, status, created_at, verified_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'verified', ?, ?);
                """,
                (
                    backup_id,
                    file_name,
                    str(final_path),
                    size_bytes,
                    checksum,
                    Config.SCHEMA_VERSION,
                    created_at,
                    created_at,
                ),
            )

    logger.info("Created managed backup %s (%d bytes)", backup_id, size_bytes)
    return {
        "backup_id": backup_id,
        "file_name": file_name,
        "file_path": str(final_path),
        "file_size_bytes": size_bytes,
        "checksum_sha256": checksum,
        "schema_version": Config.SCHEMA_VERSION,
        "status": "verified",
        "created_at": created_at,
    }


def list_managed_backups(db_path, include_deleted=False):
    """Return managed backup metadata ordered newest first."""
    query = (
        "SELECT backup_id, file_name, file_size_bytes, checksum_sha256, "
        "schema_version, status, created_at, verified_at, deleted_at "
        "FROM managed_backups "
    )
    if not include_deleted:
        query += "WHERE status != 'deleted' "
    query += "ORDER BY created_at DESC, id DESC;"

    with db_session(db_path) as conn:
        return [dict(r) for r in conn.execute(query).fetchall()]


def verify_managed_backup(db_path, backup_id, backup_dir=None):
    """Verify backup existence, SHA-256 checksum, and SQLite integrity."""
    if not isinstance(backup_id, str) or not _SAFE_BACKUP_ID_RE.match(backup_id.strip()):
        raise ValueError("Invalid backup_id format")
    backup_id = backup_id.strip()

    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM managed_backups WHERE backup_id = ?;", (backup_id,)
        ).fetchone()
    if row is None:
        raise ValueError(f"Backup '{backup_id}' not found")

    target_dir = Path(backup_dir or Path(row["file_path"]).parent).resolve()
    safe_path = _resolve_safe_backup_path(target_dir, row["file_name"])
    now_iso = datetime.now(timezone.utc).isoformat()

    if not safe_path.exists():
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "UPDATE managed_backups SET status = 'missing' WHERE backup_id = ?;",
                (backup_id,),
            )
        return {
            "backup_id": backup_id,
            "valid": False,
            "status": "missing",
            "reason": "Backup file missing on disk",
        }

    actual_checksum = _compute_file_sha256(safe_path)
    if not hmac.compare_digest(actual_checksum.lower(), row["checksum_sha256"].lower()):
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "UPDATE managed_backups SET status = 'corrupted' WHERE backup_id = ?;",
                (backup_id,),
            )
        return {
            "backup_id": backup_id,
            "valid": False,
            "status": "corrupted",
            "reason": "SHA-256 checksum mismatch",
        }

    try:
        b_conn = sqlite3.connect(f"file:{safe_path}?mode=ro", uri=True)
        try:
            ic = b_conn.execute("PRAGMA integrity_check(1);").fetchone()
            fk = b_conn.execute("PRAGMA foreign_key_check;").fetchall()
            if not ic or str(ic[0]).lower() != "ok" or fk:
                raise sqlite3.DatabaseError("SQLite integrity or FK check failed")
        finally:
            b_conn.close()
    except sqlite3.Error:
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "UPDATE managed_backups SET status = 'corrupted' WHERE backup_id = ?;",
                (backup_id,),
            )
        return {
            "backup_id": backup_id,
            "valid": False,
            "status": "corrupted",
            "reason": "SQLite database integrity check failed",
        }

    with db_transaction(db_path, immediate=True) as conn:
        conn.execute(
            "UPDATE managed_backups SET status = 'verified', verified_at = ? WHERE backup_id = ?;",
            (now_iso, backup_id),
        )

    return {
        "backup_id": backup_id,
        "valid": True,
        "status": "verified",
        "schema_version": row["schema_version"],
        "checksum_sha256": actual_checksum,
        "verified_at": now_iso,
    }


def run_backup_retention(
    db_path, backup_dir=None, max_count=None, max_age_days=None, apply=False
):
    """Apply or dry-run retention policy while protecting the last valid backup."""
    eff_max_count = (
        int(max_count)
        if max_count is not None
        else int(getattr(Config, "BACKUP_RETENTION_MAX_COUNT", 10))
    )
    eff_max_age = (
        int(max_age_days)
        if max_age_days is not None
        else int(getattr(Config, "BACKUP_RETENTION_MAX_AGE_DAYS", 30))
    )
    if eff_max_count < 1 or eff_max_age < 0:
        raise ValueError("Retention max_count must be >= 1 and max_age_days >= 0")

    run_id = f"ret_{uuid.uuid4().hex}"
    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()
    cutoff_dt = now_dt - timedelta(days=eff_max_age)

    with _BACKUP_LOCK:
        with db_transaction(db_path, immediate=True) as conn:
            rows = conn.execute(
                "SELECT * FROM managed_backups WHERE status != 'deleted' "
                "ORDER BY created_at DESC, id DESC;"
            ).fetchall()

            verified_remaining = sum(1 for r in rows if r["status"] == "verified")
            actions = []

            for idx, row in enumerate(rows):
                bid = row["backup_id"]
                status = row["status"]
                created_dt = _parse_iso(row["created_at"])

                exceeds_count = idx >= eff_max_count
                exceeds_age = created_dt < cutoff_dt
                if not (exceeds_count or exceeds_age):
                    continue

                if status == "restoring":
                    actions.append(
                        {"backup_id": bid, "action": "skipped_restoring", "reason": "Backup is currently restoring"}
                    )
                    conn.execute(
                        "INSERT INTO backup_retention_log (retention_run_id, backup_id, action, reason, executed_at) "
                        "VALUES (?, ?, 'skipped_restoring', 'Backup is currently restoring', ?);",
                        (run_id, bid, now_iso),
                    )
                    continue

                if status == "verified" and verified_remaining <= 1:
                    actions.append(
                        {"backup_id": bid, "action": "skipped_last_valid", "reason": "Preserving last remaining valid backup"}
                    )
                    conn.execute(
                        "INSERT INTO backup_retention_log (retention_run_id, backup_id, action, reason, executed_at) "
                        "VALUES (?, ?, 'skipped_last_valid', 'Preserving last remaining valid backup', ?);",
                        (run_id, bid, now_iso),
                    )
                    continue

                reason = "Exceeded max count" if exceeds_count else "Exceeded max age"
                target_dir = Path(backup_dir or Path(row["file_path"]).parent).resolve()
                safe_path = _resolve_safe_backup_path(target_dir, row["file_name"])

                if not apply:
                    actions.append({"backup_id": bid, "action": "dry_run_delete", "reason": reason})
                    conn.execute(
                        "INSERT INTO backup_retention_log (retention_run_id, backup_id, action, reason, executed_at) "
                        "VALUES (?, ?, 'dry_run_delete', ?, ?);",
                        (run_id, bid, reason, now_iso),
                    )
                    if status == "verified":
                        verified_remaining -= 1
                    continue

                if safe_path.exists():
                    safe_path.unlink()
                    act = "deleted"
                else:
                    act = "missing_file"

                conn.execute(
                    "UPDATE managed_backups SET status = 'deleted', deleted_at = ? WHERE backup_id = ?;",
                    (now_iso, bid),
                )
                conn.execute(
                    "INSERT INTO backup_retention_log (retention_run_id, backup_id, action, reason, executed_at) "
                    "VALUES (?, ?, ?, ?, ?);",
                    (run_id, bid, act, reason, now_iso),
                )
                actions.append({"backup_id": bid, "action": act, "reason": reason})
                if status == "verified":
                    verified_remaining -= 1

    return {
        "retention_run_id": run_id,
        "dry_run": not apply,
        "actions_count": len(actions),
        "actions": actions,
    }
