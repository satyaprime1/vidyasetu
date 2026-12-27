"""Disaster recovery verification and atomic SQLite restoration service."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from config import Config
from database import db_session, db_transaction
from services.data_integrity import REQUIRED_TABLES
from services.managed_backup_service import (
    _resolve_safe_backup_path,
    create_managed_backup,
    verify_managed_backup,
)


def verify_restore_readiness(db_path, backup_id, backup_dir=None):
    """Non-destructively verify backup checksum, schema compatibility, and tables."""
    restore_id = f"chk_{uuid.uuid4().hex}"
    now_iso = datetime.now(timezone.utc).isoformat()

    ver = verify_managed_backup(db_path, backup_id, backup_dir=backup_dir)
    if not ver["valid"]:
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO disaster_restore_log (restore_id, backup_id, status, details, executed_at) "
                "VALUES (?, ?, 'verification_failed', ?, ?);",
                (restore_id, backup_id, ver["reason"], now_iso),
            )
        return {"ready": False, "restore_id": restore_id, "backup_id": backup_id, "reason": ver["reason"]}

    if ver["schema_version"] not in Config.SUPPORTED_SCHEMA_VERSIONS:
        reason = f"Incompatible schema_version '{ver['schema_version']}'"
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO disaster_restore_log (restore_id, backup_id, status, details, executed_at) "
                "VALUES (?, ?, 'verification_failed', ?, ?);",
                (restore_id, backup_id, reason, now_iso),
            )
        return {"ready": False, "restore_id": restore_id, "backup_id": backup_id, "reason": reason}

    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT file_name, file_path FROM managed_backups WHERE backup_id = ?;",
            (backup_id,),
        ).fetchone()
    safe_path = _resolve_safe_backup_path(
        backup_dir or Path(row["file_path"]).parent, row["file_name"]
    )

    b_conn = sqlite3.connect(f"file:{safe_path}?mode=ro", uri=True)
    try:
        tables = {
            r[0]
            for r in b_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
        }
    finally:
        b_conn.close()

    missing = sorted(set(REQUIRED_TABLES) - tables)
    if missing:
        reason = f"Backup missing required tables: {', '.join(missing)}"
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO disaster_restore_log (restore_id, backup_id, status, details, executed_at) "
                "VALUES (?, ?, 'verification_failed', ?, ?);",
                (restore_id, backup_id, reason, now_iso),
            )
        return {"ready": False, "restore_id": restore_id, "backup_id": backup_id, "reason": reason}

    with db_transaction(db_path, immediate=True) as conn:
        conn.execute(
            "INSERT INTO disaster_restore_log (restore_id, backup_id, status, details, executed_at) "
            "VALUES (?, ?, 'verified_ok', 'Backup verified ready for disaster restore', ?);",
            (restore_id, backup_id, now_iso),
        )

    return {
        "ready": True,
        "restore_id": restore_id,
        "backup_id": backup_id,
        "schema_version": ver["schema_version"],
        "checksum_sha256": ver["checksum_sha256"],
    }


def execute_disaster_restore(db_path, backup_id, backup_dir=None, confirm=False):
    """Verify backup, take pre-restore snapshot, and restore SQLite safely."""
    if not confirm:
        raise ValueError("Explicit confirmation (confirm=True) is required before restoring database")

    readiness = verify_restore_readiness(db_path, backup_id, backup_dir=backup_dir)
    if not readiness["ready"]:
        raise ValueError(f"Backup '{backup_id}' failed restore verification: {readiness['reason']}")

    restore_id = f"dr_{uuid.uuid4().hex}"
    now_iso = datetime.now(timezone.utc).isoformat()
    eff_backup_dir = backup_dir or Config.MANAGED_BACKUP_DIR

    # Take a verified pre-restore snapshot before marking target 'restoring'
    pre_snap = create_managed_backup(db_path, backup_dir=eff_backup_dir)
    pre_backup_id = pre_snap["backup_id"]

    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT file_name, file_path FROM managed_backups WHERE backup_id = ?;",
            (backup_id,),
        ).fetchone()
    safe_backup_path = _resolve_safe_backup_path(
        backup_dir or Path(row["file_path"]).parent, row["file_name"]
    )

    with db_transaction(db_path, immediate=True) as conn:
        conn.execute(
            "UPDATE managed_backups SET status = 'restoring' WHERE backup_id = ?;",
            (backup_id,),
        )

    try:
        src_conn = sqlite3.connect(f"file:{safe_backup_path}?mode=ro", uri=True)
        dst_conn = sqlite3.connect(db_path, timeout=30.0)
        try:
            src_conn.backup(dst_conn)
            ic = dst_conn.execute("PRAGMA integrity_check(1);").fetchone()
            if not ic or str(ic[0]).lower() != "ok":
                raise RuntimeError("Restored database failed integrity_check")
        finally:
            dst_conn.close()
            src_conn.close()
    except Exception as exc:
        # Roll back to pre-restore snapshot
        pre_path = _resolve_safe_backup_path(eff_backup_dir, pre_snap["file_name"])
        s_conn = sqlite3.connect(f"file:{pre_path}?mode=ro", uri=True)
        d_conn = sqlite3.connect(db_path, timeout=30.0)
        try:
            s_conn.backup(d_conn)
        finally:
            d_conn.close()
            s_conn.close()
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "UPDATE managed_backups SET status = 'verified' WHERE backup_id = ?;",
                (backup_id,),
            )
            conn.execute(
                "INSERT INTO disaster_restore_log (restore_id, backup_id, pre_restore_backup_id, status, details, executed_at) "
                "VALUES (?, ?, ?, 'failed_rolled_back', ?, ?);",
                (restore_id, backup_id, pre_backup_id, f"Restored from pre-restore snapshot after error: {exc}", now_iso),
            )
        raise

    with db_transaction(db_path, immediate=True) as conn:
        conn.execute(
            "UPDATE managed_backups SET status = 'verified' WHERE backup_id = ?;",
            (backup_id,),
        )
        conn.execute(
            "INSERT INTO disaster_restore_log (restore_id, backup_id, pre_restore_backup_id, status, details, executed_at) "
            "VALUES (?, ?, ?, 'restored', 'Disaster recovery completed and verified', ?);",
            (restore_id, backup_id, pre_backup_id, now_iso),
        )

    return {
        "status": "restored",
        "restore_id": restore_id,
        "backup_id": backup_id,
        "pre_restore_backup_id": pre_backup_id,
        "executed_at": now_iso,
    }
