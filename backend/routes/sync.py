"""Conflict-safe batch synchronization route for VidyaSetu."""

import json
import sqlite3
from flask import Blueprint, current_app, jsonify
from database import get_db_connection
from services.validation import (
    error_response,
    is_valid_iso_timestamp,
    parse_json_body,
    parse_positive_int,
    require_non_empty_str,
)

sync_bp = Blueprint("sync", __name__, url_prefix="/api")

VALID_ENTITY_TYPES = {"learning_progress", "quiz_attempts", "notes", "activity"}
VALID_PROGRESS_STATUSES = {"not_started", "in_progress", "completed"}
VALID_NOTE_LANGUAGES = {"en", "te", "bilingual"}


def _apply_entity_effect(conn, student_id, event_id, entity_type, entity_id, payload, client_ts):
    """Apply validated entity-specific state changes inside the event savepoint."""
    if entity_type == "learning_progress":
        lesson_id, err = parse_positive_int(payload.get("lesson_id", entity_id), "lesson_id")
        if err:
            return err
        status = payload.get("status")
        if not isinstance(status, str) or status.strip() not in VALID_PROGRESS_STATUSES:
            return "'payload.status' must be one of: not_started, in_progress, completed"
        status = status.strip()
        completion_percent = payload.get("completion_percent", 0)
        if (
            isinstance(completion_percent, bool)
            or not isinstance(completion_percent, int)
            or not (0 <= completion_percent <= 100)
        ):
            return "'payload.completion_percent' must be an integer between 0 and 100"

        lesson_exists = conn.execute(
            "SELECT id FROM lessons WHERE id = ?;", (lesson_id,)
        ).fetchone()
        if lesson_exists is None:
            return f"Referenced lesson_id {lesson_id} does not exist"

        conn.execute(
            """
            INSERT INTO learning_progress (
                student_id, lesson_id, status, completion_percent,
                last_accessed_at, sync_event_id
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, lesson_id) DO UPDATE SET
                status = excluded.status,
                completion_percent = excluded.completion_percent,
                last_accessed_at = excluded.last_accessed_at,
                sync_event_id = excluded.sync_event_id,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (student_id, lesson_id, status, completion_percent, client_ts, event_id),
        )
        return None

    if entity_type == "notes":
        title = payload.get("title")
        body = payload.get("body")
        language = payload.get("language", "en")
        if not isinstance(title, str) or not title.strip():
            return "'payload.title' must be a non-empty string"
        if not isinstance(body, str) or not body.strip():
            return "'payload.body' must be a non-empty string"
        if not isinstance(language, str) or language.strip() not in VALID_NOTE_LANGUAGES:
            return "'payload.language' must be one of: en, te, bilingual"

        lesson_id = payload.get("lesson_id")
        parsed_lesson_id = None
        if lesson_id is not None:
            parsed_lesson_id, err = parse_positive_int(lesson_id, "payload.lesson_id")
            if err:
                return err
            lesson_exists = conn.execute(
                "SELECT id FROM lessons WHERE id = ?;", (parsed_lesson_id,)
            ).fetchone()
            if lesson_exists is None:
                return f"Referenced lesson_id {parsed_lesson_id} does not exist"

        conn.execute(
            """
            INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                student_id,
                parsed_lesson_id,
                title.strip(),
                body.strip(),
                language.strip(),
                event_id,
            ),
        )
        return None

    # 'quiz_attempts' and 'activity' are recorded in activity_events without trusting client quiz scores.
    return None


def _validate_event_shape(event):
    """Validate required fields and types of a single sync event."""
    if not isinstance(event, dict):
        return None, "Each event must be a JSON object"

    event_id, err = require_non_empty_str(event, "event_id")
    if err:
        return None, err

    event_type, err = require_non_empty_str(event, "event_type")
    if err:
        return None, err

    entity_type, err = require_non_empty_str(event, "entity_type")
    if err or entity_type not in VALID_ENTITY_TYPES:
        return None, f"'entity_type' must be one of: {', '.join(sorted(VALID_ENTITY_TYPES))}"

    raw_entity_id = event.get("entity_id")
    if raw_entity_id is None or (isinstance(raw_entity_id, str) and not raw_entity_id.strip()):
        return None, "'entity_id' must be non-empty"
    entity_id = str(raw_entity_id).strip()

    client_timestamp = event.get("client_timestamp")
    if not is_valid_iso_timestamp(client_timestamp):
        return None, "'client_timestamp' must be a valid ISO-8601 timestamp"

    payload = event.get("payload", {})
    if not isinstance(payload, dict):
        return None, "'payload' must be a JSON object"

    return {
        "event_id": event_id,
        "event_type": event_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "client_timestamp": client_timestamp.strip(),
        "payload": payload,
    }, None


@sync_bp.route("/sync", methods=["POST"])
def sync_events():
    """Process batched offline events with savepoint-isolated transaction safety."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, err = require_non_empty_str(data, "student_id")
    if err:
        return error_response(err, 400)

    events = data.get("events")
    if not isinstance(events, list) or len(events) == 0:
        return error_response("'events' must be a non-empty array", 400)

    applied_event_ids = []
    skipped_duplicate_ids = []
    rejected_events = []

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            with conn:
                for idx, raw_event in enumerate(events):
                    raw_event_id = (
                        raw_event.get("event_id")
                        if isinstance(raw_event, dict)
                        else None
                    )
                    validated, validation_err = _validate_event_shape(raw_event)
                    if validation_err:
                        rejected_events.append(
                            {
                                "index": idx,
                                "event_id": raw_event_id,
                                "reason": validation_err,
                            }
                        )
                        continue

                    event_id = validated["event_id"]
                    savepoint_name = f"sp_event_{idx}"
                    conn.execute(f"SAVEPOINT {savepoint_name};")
                    try:
                        existing = conn.execute(
                            "SELECT id FROM activity_events WHERE event_id = ?;",
                            (event_id,),
                        ).fetchone()
                        if existing is not None:
                            conn.execute(f"RELEASE SAVEPOINT {savepoint_name};")
                            skipped_duplicate_ids.append(event_id)
                            continue

                        conn.execute(
                            """
                            INSERT INTO activity_events (
                                event_id, student_id, event_type, entity_type,
                                entity_id, payload_json, client_timestamp, sync_status
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, 'synced');
                            """,
                            (
                                event_id,
                                student_id,
                                validated["event_type"],
                                validated["entity_type"],
                                validated["entity_id"],
                                json.dumps(validated["payload"]),
                                validated["client_timestamp"],
                            ),
                        )

                        effect_err = _apply_entity_effect(
                            conn,
                            student_id,
                            event_id,
                            validated["entity_type"],
                            validated["entity_id"],
                            validated["payload"],
                            validated["client_timestamp"],
                        )
                        if effect_err:
                            conn.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name};")
                            conn.execute(f"RELEASE SAVEPOINT {savepoint_name};")
                            rejected_events.append(
                                {
                                    "index": idx,
                                    "event_id": event_id,
                                    "reason": effect_err,
                                }
                            )
                            continue

                        conn.execute(f"RELEASE SAVEPOINT {savepoint_name};")
                        applied_event_ids.append(event_id)
                    except sqlite3.Error as exc:
                        conn.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name};")
                        conn.execute(f"RELEASE SAVEPOINT {savepoint_name};")
                        rejected_events.append(
                            {
                                "index": idx,
                                "event_id": event_id,
                                "reason": f"Database error: {exc}",
                            }
                        )
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return error_response(f"Database error during sync: {exc}", 500)

    overall_status = "partial" if rejected_events and (applied_event_ids or skipped_duplicate_ids) else (
        "error" if rejected_events and not applied_event_ids and not skipped_duplicate_ids else "success"
    )
    http_status = 400 if overall_status == "error" else 200

    return (
        jsonify(
            {
                "status": overall_status,
                "applied_event_ids": applied_event_ids,
                "skipped_duplicate_ids": skipped_duplicate_ids,
                "rejected_events": rejected_events,
                "conflicts": [],
            }
        ),
        http_status,
    )
