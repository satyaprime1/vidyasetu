"""Learning progress routes for VidyaSetu."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.authorization import is_auth_required, require_auth, resolve_authorized_student_id
from services.learning_insights_service import invalidate_insights_cache
from services.progress_service import get_student_progress_overview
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


@progress_bp.route("/progress", methods=["GET"])
@require_auth()
def get_progress_by_query():
    """Retrieve full student progress overview via ?student_id=..."""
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
    return _fetch_student_progress(student_id)


@progress_bp.route("/progress/<student_id>", methods=["GET"])
@require_auth()
def get_progress_by_path(student_id):
    """Retrieve full student progress overview via /api/progress/<student_id>."""
    if not isinstance(student_id, str) or not student_id.strip():
        return error_response("'student_id' must be a non-empty string", 400)
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err
    return _fetch_student_progress(resolved_id)


def _fetch_student_progress(student_id):
    default_limit = int(current_app.config.get("DEFAULT_ACTIVITY_PAGE_SIZE", 20))
    max_limit = int(current_app.config.get("MAX_ACTIVITY_PAGE_SIZE", 100))

    raw_page = request.args.get("activity_page")
    if raw_page is None:
        activity_page = 1
    else:
        activity_page, err = parse_positive_int(raw_page, "activity_page")
        if err:
            return error_response(err, 400)

    raw_limit = request.args.get("activity_limit")
    if raw_limit is None:
        activity_limit = default_limit
    else:
        activity_limit, err = parse_positive_int(raw_limit, "activity_limit")
        if err:
            return error_response(err, 400)
        if activity_limit > max_limit:
            return error_response(
                f"'activity_limit' cannot exceed maximum page size of {max_limit}",
                400,
            )

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            overview = get_student_progress_overview(
                conn,
                student_id,
                activity_page=activity_page,
                activity_limit=activity_limit,
            )
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response("Database error while retrieving student progress", 500)

    return jsonify({"status": "success", **overview}), 200


@progress_bp.route("/progress", methods=["POST"])
@require_auth()
def record_progress():
    """Persist validated student lesson progress linked to server-graded quizzes."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    raw_student_id = data.get("student_id")
    if raw_student_id is not None:
        raw_student_id, err = require_non_empty_str(data, "student_id")
        if err:
            return error_response(err, 400)
    elif not is_auth_required():
        return error_response("'student_id' must be a non-empty string", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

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

    is_revision = data.get("is_revision", False)
    if not isinstance(is_revision, bool):
        return error_response("'is_revision' must be a boolean", 400)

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

    revision_increment = 1 if is_revision else 0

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
                        last_accessed_at, sync_event_id, verified_quiz_attempt_id, revision_count
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(student_id, lesson_id) DO UPDATE SET
                        status = excluded.status,
                        completion_percent = excluded.completion_percent,
                        last_accessed_at = excluded.last_accessed_at,
                        sync_event_id = excluded.sync_event_id,
                        revision_count = learning_progress.revision_count + excluded.revision_count,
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
                        revision_increment,
                    ),
                )

                rev_row = conn.execute(
                    "SELECT revision_count FROM learning_progress WHERE student_id = ? AND lesson_id = ?;",
                    (student_id, lesson_id),
                ).fetchone()
                current_revision_count = rev_row["revision_count"] if rev_row else revision_increment

                if is_revision:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO activity_events (
                            event_id, student_id, event_type, entity_type,
                            entity_id, payload_json, client_timestamp, sync_status
                        )
                        VALUES (?, ?, 'lesson_revision', 'learning_progress', ?, ?, ?, 'synced');
                        """,
                        (
                            f"rev_{sync_event_id}",
                            student_id,
                            str(lesson_id),
                            json.dumps({"lesson_id": lesson_id, "status": status}),
                            activity_timestamp,
                        ),
                    )
        finally:
            conn.close()
    except sqlite3.IntegrityError as exc:
        return error_response(f"Progress conflict or duplicate sync_event_id: {exc}", 409)
    except sqlite3.Error:
        return error_response("Database error while saving progress", 500)

    invalidate_insights_cache(student_id)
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
                    "revision_count": current_revision_count,
                    "verified_quiz_attempt_id": verified_attempt_id,
                    "verified_quiz_score": verified_quiz_score,
                },
            }
        ),
        200,
    )
