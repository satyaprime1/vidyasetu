"""Authentication API endpoints for VidyaSetu."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.auth_audit import record_auth_event
from services.auth_service import (
    AuthError,
    authenticate_user,
    enroll_with_token,
)
from services.authorization import (
    extract_bearer_token,
    require_auth,
)
from services.rate_limiter import rate_limiter
from services.token_service import (
    TokenError,
    issue_token_pair,
    revoke_session_family,
    rotate_refresh_token,
    verify_access_token,
)
from services.validation import error_response, parse_json_body

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/enroll", methods=["POST"])
def enroll():
    """Consume a one-time enrollment token and create a student/admin account."""
    if current_app.config.get("RATE_LIMIT_ENABLED", True):
        rate_key = f"enroll:{request.remote_addr or 'anon'}"
        limit = int(current_app.config.get("AUTH_ENROLL_RATE_LIMIT_PER_MINUTE", 10))
        allowed, retry_after = rate_limiter.check(rate_key, limit)
        if not allowed:
            resp, code = error_response(
                "Too many enrollment attempts; please retry shortly", 429
            )
            resp.headers["Retry-After"] = str(retry_after)
            return resp, code

    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    db_path = current_app.config.get("DATABASE_PATH")
    try:
        account = enroll_with_token(
            db_path,
            enrollment_token=data.get("enrollment_token"),
            username=data.get("username"),
            password=data.get("password"),
        )
    except AuthError as exc:
        return error_response(exc.message, exc.status_code, details={"code": exc.code})
    except sqlite3.Error:
        return error_response("Database error during enrollment", 500)

    return jsonify({"status": "success", "success": True, "account": account}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate credentials and issue access + refresh tokens."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    raw_username = data.get("username")
    norm_username = (
        raw_username.strip().lower() if isinstance(raw_username, str) else "unknown"
    )
    if current_app.config.get("RATE_LIMIT_ENABLED", True):
        rate_key = f"login:{request.remote_addr or 'anon'}:{norm_username}"
        limit = int(current_app.config.get("AUTH_LOGIN_RATE_LIMIT_PER_MINUTE", 10))
        allowed, retry_after = rate_limiter.check(rate_key, limit)
        if not allowed:
            resp, code = error_response(
                "Too many login attempts; please retry shortly", 429
            )
            resp.headers["Retry-After"] = str(retry_after)
            return resp, code

    db_path = current_app.config.get("DATABASE_PATH")
    try:
        account = authenticate_user(
            db_path,
            username=raw_username,
            password=data.get("password"),
            max_failed_attempts=int(
                current_app.config.get("AUTH_MAX_FAILED_LOGINS", 5)
            ),
            lockout_seconds=int(current_app.config.get("AUTH_LOCKOUT_SECONDS", 300)),
        )
        tokens = issue_token_pair(
            db_path,
            account_id=account["account_id"],
            access_ttl_seconds=int(
                current_app.config.get("ACCESS_TOKEN_TTL_SECONDS", 900)
            ),
            refresh_ttl_seconds=int(
                current_app.config.get("REFRESH_TOKEN_TTL_SECONDS", 7 * 24 * 3600)
            ),
        )
    except AuthError as exc:
        return error_response(exc.message, exc.status_code, details={"code": exc.code})
    except sqlite3.Error:
        return error_response("Database error during login", 500)

    tokens.pop("_refresh_hash", None)
    return (
        jsonify(
            {
                "status": "success",
                "success": True,
                "access_token": tokens["access_token"],
                "refresh_token": tokens["refresh_token"],
                "token_type": tokens["token_type"],
                "access_token_expires_at": tokens["access_token_expires_at"],
                "refresh_token_expires_at": tokens["refresh_token_expires_at"],
                "student": account,
                "role": account["role"],
            }
        ),
        200,
    )


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    """Rotate refresh token and issue a fresh access + refresh token pair."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    db_path = current_app.config.get("DATABASE_PATH")
    try:
        result = rotate_refresh_token(
            db_path,
            raw_refresh_token=data.get("refresh_token"),
            access_ttl_seconds=int(
                current_app.config.get("ACCESS_TOKEN_TTL_SECONDS", 900)
            ),
            refresh_ttl_seconds=int(
                current_app.config.get("REFRESH_TOKEN_TTL_SECONDS", 7 * 24 * 3600)
            ),
        )
    except TokenError as exc:
        return error_response(exc.message, exc.status_code, details={"code": exc.code})
    except sqlite3.Error:
        return error_response("Database error during token refresh", 500)

    return (
        jsonify(
            {
                "status": "success",
                "success": True,
                "access_token": result["access_token"],
                "refresh_token": result["refresh_token"],
                "token_type": result["token_type"],
                "access_token_expires_at": result["access_token_expires_at"],
                "refresh_token_expires_at": result["refresh_token_expires_at"],
                "student": result["account"],
                "role": result["account"]["role"],
            }
        ),
        200,
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Revoke the caller's active session family."""
    db_path = current_app.config.get("DATABASE_PATH")
    bearer = extract_bearer_token()
    data = request.get_json(silent=True) if request.is_json else {}
    raw_refresh = data.get("refresh_token") if isinstance(data, dict) else None

    if not bearer and not raw_refresh:
        return error_response(
            "Provide an Authorization Bearer token or refresh_token to logout", 401
        )

    revoked = 0
    account = verify_access_token(db_path, bearer) if bearer else None
    if bearer:
        revoked += revoke_session_family(db_path, raw_token=bearer)
    if isinstance(raw_refresh, str) and raw_refresh.strip():
        revoked += revoke_session_family(db_path, raw_token=raw_refresh.strip())

    if revoked == 0:
        return error_response("Invalid or already revoked session", 401)

    record_auth_event(
        db_path,
        "logout",
        success=True,
        account_id=account["account_id"] if account else None,
        student_id=account["student_id"] if account else None,
        metadata={"revoked_sessions": revoked},
    )

    return (
        jsonify(
            {
                "status": "success",
                "success": True,
                "revoked_sessions": revoked,
            }
        ),
        200,
    )


@auth_bp.route("/me", methods=["GET"])
@require_auth()
def me():
    """Return the authenticated account identity and role."""
    account = getattr(g, "auth_account", None)
    return (
        jsonify(
            {
                "status": "success",
                "success": True,
                "account": account,
                "student_id": account["student_id"],
                "role": account["role"],
            }
        ),
        200,
    )
