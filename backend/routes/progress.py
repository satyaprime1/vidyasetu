"""Learning progress route for VidyaSetu."""

import sqlite3
import uuid
from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify
from database import get_db_connection
from services.validation import (
    error_response,
    is_valid_iso_timestamp,
    parse_json_body,
    parse_positive_int,
    require_non_empty_str,
)

progress_bp = Blueprint("progress", __name__, url_prefix="/api")

VALID_STATUSES = {"not_started", "in_progress", "completed"}
DEFAULT_COMPLETION_BY_STATUS = {
    "not_started": 0,
    "in_progress": 50,
    "completed": 100,
}


@progress_bp.route("/progress", methods=["POST"])
def record_progress():
    """Persist validated student lesson progress linked to server-graded quizzes."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, err = require_non_empty_str(data, "student_id")
    if err:
        return error_response(err, 400)

    lesson_id, err = parse_positive_int(data.get("lesson_id"), "lesson_id")
    if err:
        return error_response(err, 400)

    status, err = require_non_empty_str(data, "status")
    if err or status not in VALID_STATUSES:
        return error_response(
            "'status' must be one of: not_started, in_progress, completed", 400
        )

    completion_percent = data.get("completion_percent")
    if completion_percent is None:
        completion_percent = DEFAULT_COMPLETION_BY_STATUS[status]
    elif (
        isinstance(completion_percent, bool)
        or not isinstance(completion_percent, int)
        or not (0 <= completion_percent <= 100)
    ):
        return error_response(
            "'completion_percent' must be an integer between 0 and 100", 400
        )

    activity_timestamp = data.get("activity_timestamp")
    if activity_timestamp is not None:
        if not is_valid_iso_timestamp(activity_timestamp):
            return error_response(
                "'activity_timestamp' must be a valid ISO-8601 timestamp", 400
            )
        activity_timestamp = activity_timestamp.strip()
    else:
        activity_timestamp = datetime.now(timezone.utc).isoformat()

    sync_event_id = data.get("sync_event_id")
    if sync_event_id is not None:
        if not isinstance(sync_event_id, str) or not sync_event_id.strip():
            return error_response("'sync_event_id' must be a non-empty string", 400)
        sync_event_id = sync_event_id.strip()
    else:
        sync_event_id = f"prog_{uuid.uuid4().hex}"

    requested_attempt_id = data.get("quiz_attempt_id")
    parsed_attempt_id = None
    if requested_attempt_id is not None:
        parsed_attempt_id, err = parse_positive_int(
            requested_attempt_id, "quiz_attempt_id"
        )
        if err:
            return error_response(err, 400)

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            with conn:
                lesson_exists = conn.execute(
                    "SELECT id FROM lessons WHERE id = ?;", (lesson_id,)
                ).fetchone()
                if lesson_exists is None:
                    return error_response("Referenced lesson does not exist", 404)

                # Never trust frontend-submitted quiz_score; resolve authoritative server attempt.
                if parsed_attempt_id is not None:
                    attempt_row = conn.execute(
                        "SELECT id, score, total_questions FROM quiz_attempts "
                        "WHERE id = ? AND student_id = ? AND lesson_id = ?;",
                        (parsed_attempt_id, student_id, lesson_id),
                    ).fetchone()
                    if attempt_row is None:
                        return error_response(
                            "Referenced server-graded quiz_attempt_id not found for this student and lesson",
                            404,
                        )
                else:
                    attempt_row = conn.execute(
                        "SELECT id, score, total_questions FROM quiz_attempts "
                        "WHERE student_id = ? AND lesson_id = ? "
                        "ORDER BY attempted_at DESC, id DESC LIMIT 1;",
                        (student_id, lesson_id),
                    ).fetchone()

                verified_attempt_id = attempt_row["id"] if attempt_row else None
                verified_quiz_score = (
                    round((attempt_row["score"] * 100.0) / attempt_row["total_questions"], 2)
                    if attempt_row
                    else None
                )

                conn.execute(
                    """
                    INSERT INTO learning_progress (
                        student_id, lesson_id, status, completion_percent,
                        last_accessed_at, sync_event_id, verified_quiz_attempt_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(student_id, lesson_id) DO UPDATE SET
                        status = excluded.status,
                        completion_percent = excluded.completion_percent,
                        last_accessed_at = excluded.last_accessed_at,
                        sync_event_id = excluded.sync_event_id,
                        verified_quiz_attempt_id = COALESCE(
                            excluded.verified_quiz_attempt_id,
                            learning_progress.verified_quiz_attempt_id
                        ),
                        updated_at = CURRENT_TIMESTAMP;
                    """,
                    (
                        student_id,
                        lesson_id,
                        status,
                        completion_percent,
                        activity_timestamp,
                        sync_event_id,
                        verified_attempt_id,
                    ),
                )
        finally:
            conn.close()
    except sqlite3.IntegrityError as exc:
        return error_response(f"Progress conflict or duplicate sync_event_id: {exc}", 409)
    except sqlite3.Error as exc:
        return error_response(f"Database error while saving progress: {exc}", 500)

    return (
        jsonify(
            {
                "status": "success",
                "progress": {
                    "student_id": student_id,
                    "lesson_id": lesson_id,
                    "status": status,
                    "completion_percent": completion_percent,
                    "activity_timestamp": activity_timestamp,
                    "sync_event_id": sync_event_id,
                    "verified_quiz_attempt_id": verified_attempt_id,
                    "verified_quiz_score": verified_quiz_score,
                },
            }
        ),
        200,
    )
