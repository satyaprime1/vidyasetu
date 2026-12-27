"""Health check route for the VidyaSetu backend."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from services.authorization import authenticate_request, is_auth_required
from services.database_health import check_database_health
from services.validation import error_response

health_bp = Blueprint("health", __name__, url_prefix="/api")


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
