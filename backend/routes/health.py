"""Health check route for the VidyaSetu backend."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from services.database_health import check_database_health

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Verify backend and SQLite database operational readiness safely."""
    include_details = request.args.get("details", "").lower() == "true"

    try:
        healthy, checks = check_database_health(
            current_app.config.get("DATABASE_PATH")
        )
    except sqlite3.Error:
        current_app.logger.error("Database health check encountered SQLite error")
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Database connectivity check failed",
                }
            ),
            503,
        )

    if not healthy:
        payload = {"status": "error", "message": "Database readiness check failed"}
        if include_details:
            payload["checks"] = checks
        return jsonify(payload), 503

    payload = {
        "status": "success",
        "message": "VidyaSetu backend is running",
    }
    if include_details:
        payload["checks"] = checks

    return jsonify(payload), 200
