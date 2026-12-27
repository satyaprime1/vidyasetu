"""Authentication, RBAC, and student ownership enforcement helpers."""

from functools import wraps
import hmac
import sqlite3
from flask import current_app, g, request
from services.auth_audit import record_auth_event
from services.token_service import verify_access_token
from services.validation import error_response


def is_auth_required():
    """Determine whether authentication is enforced (never bypassable in production)."""
    app_env = str(current_app.config.get("APP_ENV", "development")).lower()
    legacy_dev = bool(current_app.config.get("AUTH_ALLOW_LEGACY_DEV_MODE", False))
    if app_env == "production":
        if legacy_dev:
            raise RuntimeError(
                "AUTH_ALLOW_LEGACY_DEV_MODE cannot be enabled in production"
            )
        return True
    if legacy_dev:
        return False
    return bool(current_app.config.get("AUTH_REQUIRED", True))


def extract_bearer_token():
    """Extract Bearer token from Authorization header, if present."""
    header = request.headers.get("Authorization", "")
    if not isinstance(header, str) or not header.strip():
        return None
    parts = header.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1].strip() or None


def has_valid_internal_service_key():
    """Validate X-Internal-Service-Key using constant-time comparison."""
    expected = current_app.config.get("INTERNAL_SERVICE_API_KEY") or ""
    provided = request.headers.get("X-Internal-Service-Key") or ""
    if not expected or not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def authenticate_request():
    """Authenticate current HTTP request via Bearer token and populate g.auth_account."""
    token = extract_bearer_token()
    if not token:
        return None, error_response("Authentication required", 401)
    db_path = current_app.config.get("DATABASE_PATH")
    try:
        account = verify_access_token(db_path, token)
    except sqlite3.Error:
        return None, error_response("Database error during authentication", 500)
    if not account:
        try:
            record_auth_event(
                db_path,
                "unauthorized_access_attempt",
                success=False,
                metadata={"path": request.path, "method": request.method, "reason": "invalid_or_expired_token"},
            )
        except sqlite3.Error:
            pass
        return None, error_response("Invalid or expired access token", 401)
    g.auth_account = account
    return account, None


def require_auth(roles=None):
    """Decorator enforcing Bearer authentication and optional role membership."""
    allowed_roles = frozenset(roles) if roles else None

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not is_auth_required():
                return fn(*args, **kwargs)

            account, err_resp = authenticate_request()
            if err_resp:
                return err_resp

            if allowed_roles and account["role"] not in allowed_roles:
                record_auth_event(
                    current_app.config.get("DATABASE_PATH"),
                    "unauthorized_access_attempt",
                    success=False,
                    account_id=account["account_id"],
                    student_id=account["student_id"],
                    metadata={
                        "path": request.path,
                        "method": request.method,
                        "required_roles": sorted(allowed_roles),
                        "actual_role": account["role"],
                    },
                )
                return error_response("Forbidden: insufficient privileges", 403)

            return fn(*args, **kwargs)

        return wrapper

    return decorator


def require_admin_or_internal_service():
    """Decorator allowing only authenticated admins or valid internal service key."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not is_auth_required():
                return fn(*args, **kwargs)

            if has_valid_internal_service_key():
                g.auth_service = True
                return fn(*args, **kwargs)

            account, err_resp = authenticate_request()
            if err_resp:
                return err_resp

            if account["role"] != "admin":
                record_auth_event(
                    current_app.config.get("DATABASE_PATH"),
                    "unauthorized_access_attempt",
                    success=False,
                    account_id=account["account_id"],
                    student_id=account["student_id"],
                    metadata={"path": request.path, "method": request.method, "reason": "admin_or_service_required"},
                )
                return error_response(
                    "Forbidden: administrator or internal service authorization required",
                    403,
                )

            return fn(*args, **kwargs)

        return wrapper

    return decorator


def resolve_authorized_student_id(requested_student_id=None):
    """Return authoritative student_id or a 403 error if a student tries to access another ID."""
    if not is_auth_required():
        return requested_student_id, None

    account = getattr(g, "auth_account", None)
    if not account:
        return None, error_response("Authentication required", 401)

    if account["role"] == "admin":
        return (requested_student_id or account["student_id"]), None

    if requested_student_id is not None and requested_student_id != account["student_id"]:
        record_auth_event(
            current_app.config.get("DATABASE_PATH"),
            "unauthorized_access_attempt",
            success=False,
            account_id=account["account_id"],
            student_id=account["student_id"],
            metadata={
                "path": request.path,
                "method": request.method,
                "attempted_student_id": requested_student_id,
            },
        )
        return None, error_response(
            "Forbidden: cannot access or modify another student's records", 403
        )

    return account["student_id"], None
