"""Cryptographically random bearer and refresh token lifecycle management."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import uuid
from database import db_session, db_transaction
from services.auth_audit import record_auth_event


class TokenError(Exception):
    """Raised when token validation or refresh rotation fails."""

    def __init__(self, message, status_code=401, code="invalid_token"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def hash_token(raw_token):
    """Return the SHA-256 hex digest of a raw bearer or refresh token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _parse_iso(ts):
    normalized = ts.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def issue_token_pair(
    db_path,
    account_id,
    access_ttl_seconds=900,
    refresh_ttl_seconds=604800,
    family_id=None,
    conn=None,
):
    """Issue a new access + refresh token pair storing only SHA-256 hashes in SQLite."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    access_exp = (now + timedelta(seconds=int(access_ttl_seconds))).isoformat()
    refresh_exp = (now + timedelta(seconds=int(refresh_ttl_seconds))).isoformat()
    family = family_id or f"fam_{uuid.uuid4().hex}"

    raw_access = secrets.token_urlsafe(32)
    raw_refresh = secrets.token_urlsafe(32)
    access_hash = hash_token(raw_access)
    refresh_hash = hash_token(raw_refresh)

    def _insert(tx_conn):
        tx_conn.execute(
            """
            INSERT INTO auth_sessions (
                account_id, token_hash, token_type, token_family_id, issued_at, expires_at
            )
            VALUES (?, ?, 'access', ?, ?, ?);
            """,
            (account_id, access_hash, family, now_iso, access_exp),
        )
        tx_conn.execute(
            """
            INSERT INTO auth_sessions (
                account_id, token_hash, token_type, token_family_id, issued_at, expires_at
            )
            VALUES (?, ?, 'refresh', ?, ?, ?);
            """,
            (account_id, refresh_hash, family, now_iso, refresh_exp),
        )

    if conn is not None:
        _insert(conn)
    else:
        with db_transaction(db_path, immediate=True) as tx_conn:
            _insert(tx_conn)

    return {
        "access_token": raw_access,
        "refresh_token": raw_refresh,
        "token_type": "Bearer",
        "access_token_expires_at": access_exp,
        "refresh_token_expires_at": refresh_exp,
        "token_family_id": family,
        "_refresh_hash": refresh_hash,
    }


def verify_access_token(db_path, raw_access_token):
    """Verify a bearer access token against hashed SQLite sessions."""
    if not isinstance(raw_access_token, str) or not raw_access_token.strip():
        return None
    token_hash = hash_token(raw_access_token.strip())
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT s.id AS session_id, s.account_id, s.token_type, s.token_family_id,
                   s.expires_at, s.revoked_at,
                   a.student_id, a.username, a.role, a.is_active
            FROM auth_sessions s
            JOIN auth_accounts a ON a.id = s.account_id
            WHERE s.token_hash = ?;
            """,
            (token_hash,),
        ).fetchone()

        if not row:
            return None
        if row["token_type"] != "access":
            return None
        if row["revoked_at"] is not None:
            return None
        if int(row["is_active"]) != 1:
            return None
        if _parse_iso(row["expires_at"]) <= now:
            return None

    with db_transaction(db_path) as tx_conn:
        tx_conn.execute(
            "UPDATE auth_sessions SET last_used_at = ? WHERE id = ?;",
            (now_iso, row["session_id"]),
        )

    return {
        "session_id": row["session_id"],
        "account_id": row["account_id"],
        "student_id": row["student_id"],
        "username": row["username"],
        "role": row["role"],
        "is_active": bool(row["is_active"]),
        "token_family_id": row["token_family_id"],
    }


def rotate_refresh_token(
    db_path,
    raw_refresh_token,
    access_ttl_seconds=900,
    refresh_ttl_seconds=604800,
):
    """Rotate a refresh token atomically, revoking the family on token reuse."""
    if not isinstance(raw_refresh_token, str) or not raw_refresh_token.strip():
        raise TokenError("Refresh token is required", 401, "missing_token")

    token_hash = hash_token(raw_refresh_token.strip())
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute(
            """
            SELECT s.id AS session_id, s.account_id, s.token_type, s.token_family_id,
                   s.expires_at, s.revoked_at,
                   a.student_id, a.username, a.role, a.is_active
            FROM auth_sessions s
            JOIN auth_accounts a ON a.id = s.account_id
            WHERE s.token_hash = ?;
            """,
            (token_hash,),
        ).fetchone()

        if not row or row["token_type"] != "refresh":
            raise TokenError("Invalid refresh token", 401, "invalid_token")

        if row["revoked_at"] is not None:
            # Refresh-token replay detected: revoke entire session family
            conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = ?
                WHERE token_family_id = ? AND revoked_at IS NULL;
                """,
                (now_iso, row["token_family_id"]),
            )
            record_auth_event(
                db_path,
                "token_replay_detected",
                success=False,
                account_id=row["account_id"],
                student_id=row["student_id"],
                metadata={"token_family_id": row["token_family_id"]},
                conn=conn,
            )
            conn.commit()
            raise TokenError(
                "Refresh token reuse detected; session family revoked",
                401,
                "token_replay",
            )

        if int(row["is_active"]) != 1:
            raise TokenError("Account is deactivated", 401, "account_inactive")

        if _parse_iso(row["expires_at"]) <= now:
            conn.execute(
                "UPDATE auth_sessions SET revoked_at = ? WHERE id = ?;",
                (now_iso, row["session_id"]),
            )
            conn.commit()
            raise TokenError("Refresh token has expired", 401, "token_expired")

        # Revoke active access tokens in this family before issuing rotated pair
        conn.execute(
            """
            UPDATE auth_sessions
            SET revoked_at = ?
            WHERE token_family_id = ? AND token_type = 'access' AND revoked_at IS NULL;
            """,
            (now_iso, row["token_family_id"]),
        )

        issued = issue_token_pair(
            db_path,
            account_id=row["account_id"],
            access_ttl_seconds=access_ttl_seconds,
            refresh_ttl_seconds=refresh_ttl_seconds,
            family_id=row["token_family_id"],
            conn=conn,
        )

        conn.execute(
            """
            UPDATE auth_sessions
            SET revoked_at = ?, replaced_by = ?, last_used_at = ?
            WHERE id = ?;
            """,
            (now_iso, issued["_refresh_hash"], now_iso, row["session_id"]),
        )

        record_auth_event(
            db_path,
            "token_refresh",
            success=True,
            account_id=row["account_id"],
            student_id=row["student_id"],
            metadata={"token_family_id": row["token_family_id"]},
            conn=conn,
        )

    issued.pop("_refresh_hash", None)
    return {
        **issued,
        "account": {
            "account_id": row["account_id"],
            "student_id": row["student_id"],
            "username": row["username"],
            "role": row["role"],
        },
    }


def revoke_session_family(db_path, token_family_id=None, raw_token=None, account_id=None):
    """Revoke active sessions for a token family, specific token, or account."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        if token_family_id:
            cur = conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = ?
                WHERE token_family_id = ? AND revoked_at IS NULL;
                """,
                (now_iso, token_family_id),
            )
            return cur.rowcount

        if raw_token:
            token_hash = hash_token(raw_token.strip())
            row = conn.execute(
                "SELECT token_family_id FROM auth_sessions WHERE token_hash = ?;",
                (token_hash,),
            ).fetchone()
            if not row:
                return 0
            cur = conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = ?
                WHERE token_family_id = ? AND revoked_at IS NULL;
                """,
                (now_iso, row["token_family_id"]),
            )
            return cur.rowcount

        if account_id is not None:
            cur = conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = ?
                WHERE account_id = ? AND revoked_at IS NULL;
                """,
                (now_iso, account_id),
            )
            return cur.rowcount
    return 0
