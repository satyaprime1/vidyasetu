"""Adaptive learning recommendations route for VidyaSetu."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.authorization import is_auth_required, require_auth, resolve_authorized_student_id
from services.recommendation_service import generate_student_recommendations
from services.validation import error_response

recommendations_bp = Blueprint("recommendations", __name__, url_prefix="/api")


@recommendations_bp.route("/recommendations", methods=["GET"])
@require_auth()
def get_recommendations():
    """Return personalized revision recommendations based on stored SQLite activity."""
    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None:
        if not isinstance(raw_student_id, str) or not raw_student_id.strip():
            return error_response("'student_id' query parameter is required", 400)
        raw_student_id = raw_student_id.strip()
    elif not is_auth_required():
        return error_response("'student_id' query parameter is required", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    threshold = float(current_app.config.get("REVISION_SCORE_THRESHOLD", 60.0))

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            payload = generate_student_recommendations(conn, student_id, threshold)
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response(
            "Database error while generating recommendations", 500
        )

    return jsonify({"status": "success", **payload}), 200
