"""Health check route for the VidyaSetu backend."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from services.ai_provider import get_assistant_provider
from services.authorization import authenticate_request, is_auth_required
from services.database_health import check_database_health
from services.validation import error_response

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health/ready", methods=["GET"])
def readiness_check():
    """Report application liveness vs dependency readiness without exposing secrets."""
    include_details = request.args.get("details", "").lower() == "true"
    if include_details and is_auth_required():
        account, err_resp = authenticate_request()
        if err_resp:
            return err_resp
        if account["role"] != "admin":
            return error_response(
                "Forbidden: administrator role required for readiness details", 403
            )

    try:
        db_healthy, checks = check_database_health(
            current_app.config.get("DATABASE_PATH")
        )
    except sqlite3.Error:
        return error_response(
            "Database readiness check failed",
            503,
            error_code="database_not_ready",
        )

    ai_status = "connected" if get_assistant_provider() is not None else "unconfigured"
    if not db_healthy:
        resp, code = error_response(
            "Dependencies are not ready",
            503,
            error_code="dependencies_not_ready",
        )
        if include_details:
            body = resp.get_json()
            body["dependencies"] = {**checks, "ai_provider": ai_status}
            return jsonify(body), code
        return resp, code

    payload = {
        "status": "ready",
        "app": "ok",
        "database": "ok",
        "ai_provider": ai_status,
    }
    if include_details:
        payload["dependencies"] = {**checks, "ai_provider": ai_status}
    return jsonify(payload), 200


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Verify backend and SQLite database operational readiness safely."""
    include_details = request.args.get("details", "").lower() == "true"
    if include_details and is_auth_required():
        account, err_resp = authenticate_request()
        if err_resp:
            return err_resp
        if account["role"] != "admin":
            return error_response("Forbidden: administrator role required for health details", 403)

    try:
        healthy, checks = check_database_health(
            current_app.config.get("DATABASE_PATH")
        )
    except sqlite3.Error:
        current_app.logger.error("Database health check encountered SQLite error")
        return error_response(
            "Database connectivity check failed",
            503,
            error_code="database_unavailable",
        )

    if not healthy:
        details = {"checks": checks} if include_details else None
        resp, code = error_response(
            "Database readiness check failed",
            503,
            details=details,
            error_code="database_not_ready",
        )
        if include_details:
            body = resp.get_json()
            body["checks"] = checks
            return jsonify(body), code
        return resp, code

    payload = {
        "status": "success",
        "message": "VidyaSetu backend is running",
    }
    if include_details:
        payload["checks"] = checks

    return jsonify(payload), 200
