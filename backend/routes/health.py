"""Health check route for the VidyaSetu Round 1 backend."""

from flask import Blueprint, current_app, jsonify
from database import check_db_connection

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Verify backend and SQLite database operational readiness."""
    try:
        check_db_connection(current_app.config.get("DATABASE_PATH"))
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Database connectivity check failed: {exc}",
                }
            ),
            503,
        )

    return (
        jsonify(
            {
                "status": "success",
                "message": "VidyaSetu backend is running",
            }
        ),
        200,
    )
