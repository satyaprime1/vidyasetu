"""Student and administrator account enrollment, hashing, and login service."""

from datetime import datetime, timedelta, timezone
import re
import secrets
from werkzeug.security import check_password_hash, generate_password_hash
from database import db_session, db_transaction
from services.auth_audit import record_auth_event
from services.token_service import hash_token, revoke_session_family

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,63}$")
STUDENT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
VALID_ROLES = frozenset({"student", "admin"})


class AuthError(Exception):
    """Domain error for enrollment, credential, and account state checks."""

    def __init__(self, message, status_code=400, code="auth_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def normalize_username(username):
    """Validate and normalize a username to lowercase."""
    if not isinstance(username, str) or not username.strip():
        raise AuthError("'username' must be a non-empty string", 400, "invalid_username")
    normalized = username.strip().lower()
    if not USERNAME_RE.match(normalized):
        raise AuthError(
            "'username' must be 3-64 characters using lowercase letters, digits, '.', '_' or '-'",
            400,
            "invalid_username",
        )
    return normalized


def validate_password(password):
    """Validate password strength without logging or exposing the value."""
    if not isinstance(password, str) or len(password) < 8:
        raise AuthError(
            "'password' must be at least 8 characters long", 400, "weak_password"
        )
    if len(password) > 128:
        raise AuthError(
            "'password' must not exceed 128 characters", 400, "weak_password"
        )
    return password


def validate_student_id(student_id):
    """Validate student_id format."""
    if not isinstance(student_id, str) or not student_id.strip():
        raise AuthError("'student_id' must be a non-empty string", 400, "invalid_student_id")
    cleaned = student_id.strip()
    if not STUDENT_ID_RE.match(cleaned):
        raise AuthError("'student_id' contains invalid characters", 400, "invalid_student_id")
    return cleaned


def _parse_iso(ts):
    normalized = ts.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _sanitize_account(row):
    return {
        "account_id": row["id"],
        "student_id": row["student_id"],
        "username": row["username"],
        "role": row["role"],
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "last_login_at": row["last_login_at"],
    }


def create_enrollment_token(db_path, student_id, role="student", ttl_hours=24):
    """Provision a one-time, expiring enrollment token for an existing or new student."""
    cleaned_student_id = validate_student_id(student_id)
    if role not in VALID_ROLES:
        raise AuthError("'role' must be 'student' or 'admin'", 400, "invalid_role")
    if isinstance(ttl_hours, bool) or not isinstance(ttl_hours, int) or ttl_hours <= 0:
        raise AuthError("'ttl_hours' must be a positive integer", 400, "invalid_ttl")

    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    expires_iso = (now + timedelta(hours=ttl_hours)).isoformat()

    with db_transaction(db_path, immediate=True) as conn:
        existing = conn.execute(
            "SELECT id FROM auth_accounts WHERE student_id = ?;",
            (cleaned_student_id,),
        ).fetchone()
        if existing:
            raise AuthError(
                f"Account already exists for student_id '{cleaned_student_id}'",
                409,
                "student_already_enrolled",
            )

        conn.execute(
            """
            INSERT INTO auth_enrollment_tokens (
                token_hash, student_id, role, expires_at, created_at
            )
            VALUES (?, ?, ?, ?, ?);
            """,
            (token_hash, cleaned_student_id, role, expires_iso, now_iso),
        )
        record_auth_event(
            db_path,
            "enrollment_token_issued",
            success=True,
            student_id=cleaned_student_id,
            metadata={"role": role, "expires_at": expires_iso},
            conn=conn,
        )

    return {
        "enrollment_token": raw_token,
        "student_id": cleaned_student_id,
        "role": role,
        "expires_at": expires_iso,
    }


def enroll_with_token(db_path, enrollment_token, username, password):
    """Consume a one-time enrollment token and create a hashed student/admin account."""
    if not isinstance(enrollment_token, str) or not enrollment_token.strip():
        raise AuthError("'enrollment_token' is required", 400, "invalid_enrollment_token")

    normalized_username = normalize_username(username)
    validated_password = validate_password(password)
    token_hash = hash_token(enrollment_token.strip())
    password_hash = generate_password_hash(validated_password, method="pbkdf2:sha256")

    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    with db_transaction(db_path, immediate=True) as conn:
        token_row = conn.execute(
            """
            SELECT id, student_id, role, expires_at, consumed_at
            FROM auth_enrollment_tokens
            WHERE token_hash = ?;
            """,
            (token_hash,),
        ).fetchone()

        if not token_row:
            record_auth_event(
                db_path,
                "enrollment_failed",
                success=False,
                metadata={"reason": "invalid_token"},
                conn=conn,
            )
            conn.commit()
            raise AuthError("Invalid enrollment token", 400, "invalid_enrollment_token")

        if token_row["consumed_at"] is not None:
            record_auth_event(
                db_path,
                "enrollment_failed",
                success=False,
                student_id=token_row["student_id"],
                metadata={"reason": "token_already_consumed"},
                conn=conn,
            )
            conn.commit()
            raise AuthError("Enrollment token has already been used", 400, "token_consumed")

        if _parse_iso(token_row["expires_at"]) <= now:
            record_auth_event(
                db_path,
                "enrollment_failed",
                success=False,
                student_id=token_row["student_id"],
                metadata={"reason": "token_expired"},
                conn=conn,
            )
            conn.commit()
            raise AuthError("Enrollment token has expired", 400, "token_expired")

        dup_username = conn.execute(
            "SELECT id FROM auth_accounts WHERE username = ?;",
            (normalized_username,),
        ).fetchone()
        if dup_username:
            raise AuthError("Username is already taken", 409, "duplicate_username")

        dup_student = conn.execute(
            "SELECT id FROM auth_accounts WHERE student_id = ?;",
            (token_row["student_id"],),
        ).fetchone()
        if dup_student:
            raise AuthError("Student is already enrolled", 409, "duplicate_student")

        cursor = conn.execute(
            """
            INSERT INTO auth_accounts (
                student_id, username, password_hash, role, is_active, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, 1, ?, ?);
            """,
            (
                token_row["student_id"],
                normalized_username,
                password_hash,
                token_row["role"],
                now_iso,
                now_iso,
            ),
        )
        account_id = cursor.lastrowid

        conn.execute(
            "UPDATE auth_enrollment_tokens SET consumed_at = ? WHERE id = ?;",
            (now_iso, token_row["id"]),
        )

        record_auth_event(
            db_path,
            "enrollment_success",
            success=True,
            account_id=account_id,
            student_id=token_row["student_id"],
            metadata={"role": token_row["role"]},
            conn=conn,
        )

        account_row = conn.execute(
            "SELECT * FROM auth_accounts WHERE id = ?;", (account_id,)
        ).fetchone()

    return _sanitize_account(account_row)


def authenticate_user(
    db_path,
    username,
    password,
    max_failed_attempts=5,
    lockout_seconds=300,
):
    """Verify credentials with generic error messages and temporary lockout protection."""
    if not isinstance(username, str) or not username.strip() or not isinstance(password, str) or not password:
        raise AuthError("Invalid username or password", 401, "invalid_credentials")

    normalized_username = username.strip().lower()
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute(
            "SELECT * FROM auth_accounts WHERE username = ?;",
            (normalized_username,),
        ).fetchone()

        if not row:
            record_auth_event(
                db_path,
                "login_failure",
                success=False,
                metadata={"reason": "unknown_username"},
                conn=conn,
            )
            conn.commit()
            raise AuthError("Invalid username or password", 401, "invalid_credentials")

        if int(row["is_active"]) != 1:
            record_auth_event(
                db_path,
                "login_failure",
                success=False,
                account_id=row["id"],
                student_id=row["student_id"],
                metadata={"reason": "account_deactivated"},
                conn=conn,
            )
            conn.commit()
            raise AuthError("Invalid username or password", 401, "invalid_credentials")

        if row["locked_until"] and _parse_iso(row["locked_until"]) > now:
            record_auth_event(
                db_path,
                "login_failure",
                success=False,
                account_id=row["id"],
                student_id=row["student_id"],
                metadata={"reason": "temporarily_locked"},
                conn=conn,
            )
            conn.commit()
            raise AuthError(
                "Too many failed login attempts; please try again later",
                429,
                "account_temporarily_locked",
            )

        if not check_password_hash(row["password_hash"], password):
            failures = int(row["failed_login_attempts"] or 0) + 1
            locked_until = None
            if failures >= int(max_failed_attempts):
                locked_until = (
                    now + timedelta(seconds=int(lockout_seconds))
                ).isoformat()
            conn.execute(
                """
                UPDATE auth_accounts
                SET failed_login_attempts = ?, locked_until = ?, updated_at = ?
                WHERE id = ?;
                """,
                (failures, locked_until, now_iso, row["id"]),
            )
            record_auth_event(
                db_path,
                "login_failure",
                success=False,
                account_id=row["id"],
                student_id=row["student_id"],
                metadata={"reason": "bad_password", "failed_attempts": failures},
                conn=conn,
            )
            conn.commit()
            raise AuthError("Invalid username or password", 401, "invalid_credentials")

        conn.execute(
            """
            UPDATE auth_accounts
            SET failed_login_attempts = 0, locked_until = NULL,
                last_login_at = ?, updated_at = ?
            WHERE id = ?;
            """,
            (now_iso, now_iso, row["id"]),
        )
        record_auth_event(
            db_path,
            "login_success",
            success=True,
            account_id=row["id"],
            student_id=row["student_id"],
            conn=conn,
        )
        updated = conn.execute(
            "SELECT * FROM auth_accounts WHERE id = ?;", (row["id"],)
        ).fetchone()

    return _sanitize_account(updated)


def set_account_active(db_path, student_id=None, username=None, is_active=True):
    """Activate or deactivate an account; deactivation revokes active sessions."""
    if not student_id and not username:
        raise AuthError("Either 'student_id' or 'username' is required", 400)
    now_iso = datetime.now(timezone.utc).isoformat()
    active_int = 1 if is_active else 0

    with db_transaction(db_path, immediate=True) as conn:
        if student_id:
            row = conn.execute(
                "SELECT * FROM auth_accounts WHERE student_id = ?;",
                (student_id.strip(),),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM auth_accounts WHERE username = ?;",
                (username.strip().lower(),),
            ).fetchone()

        if not row:
            raise AuthError("Account not found", 404, "account_not_found")

        conn.execute(
            "UPDATE auth_accounts SET is_active = ?, updated_at = ? WHERE id = ?;",
            (active_int, now_iso, row["id"]),
        )
        record_auth_event(
            db_path,
            "account_activated" if is_active else "account_deactivated",
            success=True,
            account_id=row["id"],
            student_id=row["student_id"],
            conn=conn,
        )
        updated = conn.execute(
            "SELECT * FROM auth_accounts WHERE id = ?;", (row["id"],)
        ).fetchone()

    if not is_active:
        revoke_session_family(db_path, account_id=updated["id"])

    return _sanitize_account(updated)


def get_account_by_id(db_path, account_id):
    """Fetch sanitized account profile by primary key."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM auth_accounts WHERE id = ?;", (account_id,)
        ).fetchone()
    return _sanitize_account(row) if row else None


def get_account_by_student_id(db_path, student_id):
    """Fetch sanitized account profile by student_id."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM auth_accounts WHERE student_id = ?;", (student_id,)
        ).fetchone()
    return _sanitize_account(row) if row else None
