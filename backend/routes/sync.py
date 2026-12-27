"""Durable, conflict-safe, bulk-optimized batch synchronization routes for VidyaSetu."""

import json
import sqlite3
from datetime import datetime, timezone
import time
from flask import Blueprint, current_app, g, jsonify, request
from database import db_session, db_transaction, get_db_connection
from services.authorization import is_auth_required, require_auth, resolve_authorized_student_id
from services.event_lifecycle import (
    build_event_result,
    compute_event_payload_hash,
)
from services.learning_insights_service import invalidate_insights_cache
from services.sync_batch_service import (
    find_cached_batch_by_client_id,
    get_sync_batch_detail,
    get_sync_operational_diagnostics,
    list_student_sync_batches,
    record_sync_batch,
)
from services.sync_reliability import (
    fetch_event_status_for_student,
    list_retryable_events_for_student,
    list_student_sync_conflicts,
    resolve_sync_conflict_for_student,
    upsert_retryable_event,
)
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
SQLITE_IN_CHUNK_SIZE = 900


def _chunked(seq, size=SQLITE_IN_CHUNK_SIZE):
    for i in range(0, len(seq), size):
        yield seq[i : i + size]


def _parse_iso_dt(value):
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _fetch_existing_events(conn, event_ids):
    """Bulk-fetch already-recorded event records in chunked IN queries."""
    existing = {}
    unique_ids = list(dict.fromkeys(event_ids))
    for chunk in _chunked(unique_ids):
        placeholders = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT event_id, student_id, entity_type, entity_id, payload_json, "
            f"payload_hash, lifecycle_state, processing_attempts, conflict_reason "
            f"FROM activity_events WHERE event_id IN ({placeholders});",
            chunk,
        ).fetchall()
        for row in rows:
            existing[row["event_id"]] = row
    return existing


def _fetch_existing_progress_timestamps(conn, student_id, lesson_ids):
    """Bulk-fetch existing last_accessed_at timestamps for student lessons."""
    timestamps = {}
    unique_ids = list(dict.fromkeys(lesson_ids))
    for chunk in _chunked(unique_ids):
        placeholders = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT lesson_id, last_accessed_at FROM learning_progress "
            f"WHERE student_id = ? AND lesson_id IN ({placeholders});",
            [student_id, *chunk],
        ).fetchall()
        for row in rows:
            if row["last_accessed_at"]:
                timestamps[row["lesson_id"]] = row["last_accessed_at"]
    return timestamps


def _fetch_valid_lesson_ids(conn, lesson_ids):
    """Bulk-fetch existing lesson IDs in chunked IN queries."""
    valid = set()
    unique_ids = list(dict.fromkeys(lesson_ids))
    for chunk in _chunked(unique_ids):
        placeholders = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT id FROM lessons WHERE id IN ({placeholders});",
            chunk,
        ).fetchall()
        valid.update(row["id"] for row in rows)
    return valid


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
        "payload_hash": compute_event_payload_hash(entity_type, entity_id, payload),
    }, None


def _validate_entity_payload(entity_type, entity_id, payload):
    """Validate entity-specific payload fields and extract any referenced lesson_id."""
    if entity_type == "learning_progress":
        lesson_id, err = parse_positive_int(
            payload.get("lesson_id", entity_id), "lesson_id"
        )
        if err:
            return None, None, err
        status = payload.get("status")
        if not isinstance(status, str) or status.strip() not in VALID_PROGRESS_STATUSES:
            return None, None, "'payload.status' must be one of: not_started, in_progress, completed"
        completion_percent = payload.get("completion_percent", 0)
        if (
            isinstance(completion_percent, bool)
            or not isinstance(completion_percent, int)
            or not (0 <= completion_percent <= 100)
        ):
            return None, None, "'payload.completion_percent' must be an integer between 0 and 100"
        return {
            "lesson_id": lesson_id,
            "status": status.strip(),
            "completion_percent": completion_percent,
        }, lesson_id, None

    if entity_type == "notes":
        title = payload.get("title")
        body = payload.get("body")
        language = payload.get("language", "en")
        if not isinstance(title, str) or not title.strip():
            return None, None, "'payload.title' must be a non-empty string"
        if not isinstance(body, str) or not body.strip():
            return None, None, "'payload.body' must be a non-empty string"
        if not isinstance(language, str) or language.strip() not in VALID_NOTE_LANGUAGES:
            return None, None, "'payload.language' must be one of: en, te, bilingual"

        lesson_id = payload.get("lesson_id")
        parsed_lesson_id = None
        if lesson_id is not None:
            parsed_lesson_id, err = parse_positive_int(lesson_id, "payload.lesson_id")
            if err:
                return None, None, err

        return {
            "lesson_id": parsed_lesson_id,
            "title": title.strip(),
            "body": body.strip(),
            "language": language.strip(),
        }, parsed_lesson_id, None

    if entity_type == "quiz_attempts":
        lesson_id, err = parse_positive_int(
            payload.get("lesson_id", entity_id), "payload.lesson_id"
        )
        if err:
            return None, None, err

        score = payload.get("score")
        if isinstance(score, bool) or not isinstance(score, int) or score < 0:
            return None, None, "'payload.score' must be a non-negative integer"

        total_questions = payload.get("total_questions")
        if (
            isinstance(total_questions, bool)
            or not isinstance(total_questions, int)
            or total_questions <= 0
        ):
            return None, None, "'payload.total_questions' must be a positive integer"

        if score > total_questions:
            return None, None, "'payload.score' cannot exceed 'payload.total_questions'"

        quiz_id = None
        if payload.get("quiz_id") is not None:
            quiz_id, q_err = parse_positive_int(payload.get("quiz_id"), "payload.quiz_id")
            if q_err:
                return None, None, q_err

        answers = payload.get("answers")
        answers_json = None
        if answers is not None:
            if not isinstance(answers, (dict, list)):
                return None, None, "'payload.answers' must be an object or array"
            answers_json = json.dumps(answers)

        return {
            "lesson_id": lesson_id,
            "quiz_id": quiz_id,
            "score": score,
            "total_questions": total_questions,
            "answers_json": answers_json,
        }, lesson_id, None

    return {}, None, None


def _apply_single_entity(conn, student_id, ev, parsed_payload):
    """Apply entity-specific side effects for a single event."""
    if ev["entity_type"] == "learning_progress":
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
            (
                student_id,
                parsed_payload["lesson_id"],
                parsed_payload["status"],
                parsed_payload["completion_percent"],
                ev["client_timestamp"],
                ev["event_id"],
            ),
        )
    elif ev["entity_type"] == "notes":
        conn.execute(
            """
            INSERT INTO notes (
                student_id, lesson_id, title, body, language, sync_event_id
            )
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                student_id,
                parsed_payload["lesson_id"],
                parsed_payload["title"],
                parsed_payload["body"],
                parsed_payload["language"],
                ev["event_id"],
            ),
        )
    elif ev["entity_type"] == "quiz_attempts":
        conn.execute(
            """
            INSERT INTO quiz_attempts (
                student_id, lesson_id, quiz_id, score, total_questions,
                answers_json, attempted_at, sync_event_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(sync_event_id) DO NOTHING;
            """,
            (
                student_id,
                parsed_payload["lesson_id"],
                parsed_payload.get("quiz_id"),
                parsed_payload["score"],
                parsed_payload["total_questions"],
                parsed_payload.get("answers_json"),
                ev["client_timestamp"],
                ev["event_id"],
            ),
        )


def _sync_with_savepoints(conn, student_id, candidates, now_iso, max_retries):
    """Fallback per-event savepoint path used on concurrent IntegrityError or retryables."""
    applied_ids = []
    skipped_ids = []
    rejected = []
    conflicts = []
    results = []

    for item in candidates:
        idx = item["index"]
        ev = item["event"]
        event_id = ev["event_id"]
        sp = f"sp_event_{idx}"
        conn.execute(f"SAVEPOINT {sp};")
        try:
            stored = conn.execute(
                "SELECT student_id, entity_type, entity_id, payload_json, payload_hash, "
                "lifecycle_state, processing_attempts "
                "FROM activity_events WHERE event_id = ?;",
                (event_id,),
            ).fetchone()

            if stored is not None:
                if stored["student_id"] != student_id:
                    conn.execute(f"RELEASE SAVEPOINT {sp};")
                    reason = "event_id belongs to another student"
                    conflicts.append(
                        {"event_id": event_id, "reason": reason, "resolution": "preserved_server_state"}
                    )
                    results.append(
                        build_event_result(
                            event_id, "conflict", attempts=stored["processing_attempts"], conflict_reason=reason
                        )
                    )
                    continue

                if stored["lifecycle_state"] == "retryable":
                    attempts = stored["processing_attempts"] + 1
                    if attempts > max_retries:
                        conn.execute(f"RELEASE SAVEPOINT {sp};")
                        reason = "Maximum retry attempts exceeded"
                        rejected.append({"index": idx, "event_id": event_id, "reason": reason})
                        results.append(
                            build_event_result(
                                event_id, "rejected", retryable=False, attempts=stored["processing_attempts"], rejection_reason=reason
                            )
                        )
                        continue
                    _apply_single_entity(conn, student_id, ev, item["parsed_payload"])
                    conn.execute(
                        """
                        UPDATE activity_events
                        SET sync_status = 'synced',
                            lifecycle_state = 'processed',
                            processing_attempts = ?,
                            last_attempt_at = ?,
                            processed_at = ?,
                            last_error_code = NULL,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE event_id = ?;
                        """,
                        (attempts, now_iso, now_iso, event_id),
                    )
                    conn.execute(f"RELEASE SAVEPOINT {sp};")
                    applied_ids.append(event_id)
                    results.append(
                        build_event_result(
                            event_id, "processed", newly_processed=True, attempts=attempts
                        )
                    )
                    continue

                stored_hash = stored["payload_hash"] or compute_event_payload_hash(
                    stored["entity_type"],
                    stored["entity_id"],
                    json.loads(stored["payload_json"] or "{}"),
                )
                conn.execute(f"RELEASE SAVEPOINT {sp};")
                if stored_hash == ev["payload_hash"]:
                    skipped_ids.append(event_id)
                    results.append(
                        build_event_result(
                            event_id, "duplicate", already_processed=True, attempts=stored["processing_attempts"]
                        )
                    )
                else:
                    reason = "Conflicting payload for existing event_id"
                    conflicts.append(
                        {"event_id": event_id, "reason": reason, "resolution": "preserved_server_state"}
                    )
                    results.append(
                        build_event_result(
                            event_id, "conflict", attempts=stored["processing_attempts"], conflict_reason=reason
                        )
                    )
                continue

            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id,
                    payload_json, payload_hash, client_timestamp, sync_status,
                    lifecycle_state, processing_attempts, received_at,
                    last_attempt_at, processed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'synced', 'processed', 1, ?, ?, ?);
                """,
                (
                    event_id,
                    student_id,
                    ev["event_type"],
                    ev["entity_type"],
                    ev["entity_id"],
                    json.dumps(ev["payload"]),
                    ev["payload_hash"],
                    ev["client_timestamp"],
                    now_iso,
                    now_iso,
                    now_iso,
                ),
            )
            _apply_single_entity(conn, student_id, ev, item["parsed_payload"])
            conn.execute(f"RELEASE SAVEPOINT {sp};")
            applied_ids.append(event_id)
            results.append(
                build_event_result(event_id, "processed", newly_processed=True, attempts=1)
            )
        except sqlite3.OperationalError:
            conn.execute(f"ROLLBACK TO SAVEPOINT {sp};")
            conn.execute(f"RELEASE SAVEPOINT {sp};")
            state, attempts, can_retry = upsert_retryable_event(
                conn,
                event_id,
                student_id,
                ev["event_type"],
                ev["entity_type"],
                ev["entity_id"],
                ev["payload"],
                ev["payload_hash"],
                ev["client_timestamp"],
                now_iso,
                "TRANSIENT_DB_ERROR",
                max_retries=max_retries,
            )
            reason = "Transient database error; eligible for retry" if can_retry else "Maximum retry attempts exceeded"
            rejected.append({"index": idx, "event_id": event_id, "reason": reason})
            results.append(
                build_event_result(
                    event_id, state, retryable=can_retry, attempts=attempts, rejection_reason=reason
                )
            )
        except sqlite3.Error:
            conn.execute(f"ROLLBACK TO SAVEPOINT {sp};")
            conn.execute(f"RELEASE SAVEPOINT {sp};")
            reason = "Database constraint error"
            rejected.append({"index": idx, "event_id": event_id, "reason": reason})
            results.append(
                build_event_result(event_id, "rejected", retryable=False, attempts=1, rejection_reason=reason)
            )

    return applied_ids, skipped_ids, rejected, conflicts, results


@sync_bp.route("/sync/events/<event_id>", methods=["GET"])
@require_auth()
def get_sync_event_status(event_id):
    """Retrieve persistent lifecycle metadata for a student's sync event."""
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

    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            event_info, outcome = fetch_event_status_for_student(
                conn, event_id.strip(), student_id
            )
    except sqlite3.Error:
        return error_response("Database error while retrieving sync event status", 500)

    if outcome == "not_found":
        return error_response("Sync event not found", 404)
    if outcome == "forbidden":
        return error_response("Sync event belongs to another student", 403)

    return jsonify({"status": "success", "event": event_info}), 200


@sync_bp.route("/sync/conflicts", methods=["GET"])
@require_auth()
def list_sync_conflicts():
    """List unresolved sync conflict events for the authenticated student."""
    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None and (
        not isinstance(raw_student_id, str) or not raw_student_id.strip()
    ):
        return error_response("'student_id' must be a non-empty string", 400)
    student_id, auth_err = resolve_authorized_student_id(
        raw_student_id.strip() if isinstance(raw_student_id, str) else None
    )
    if auth_err:
        return auth_err

    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)

    limit = 20
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > 100:
            return error_response("'limit' cannot exceed 100", 400)

    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            payload = list_student_sync_conflicts(
                conn, student_id, page=page, limit=limit
            )
    except sqlite3.Error:
        return error_response("Database error while listing sync conflicts", 500)

    return jsonify({"status": "success", "student_id": student_id, **payload}), 200


@sync_bp.route("/sync/conflicts/<event_id>/resolve", methods=["POST"])
@require_auth()
def resolve_sync_conflict(event_id):
    """Resolve an ambiguous sync conflict event for the authenticated student."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    resolution, err = require_non_empty_str(data, "resolution")
    if err:
        return error_response(err, 400)

    raw_student_id = data.get("student_id")
    if raw_student_id is not None and (
        not isinstance(raw_student_id, str) or not raw_student_id.strip()
    ):
        return error_response("'student_id' must be a non-empty string", 400)
    student_id, auth_err = resolve_authorized_student_id(
        raw_student_id.strip() if isinstance(raw_student_id, str) else None
    )
    if auth_err:
        return auth_err

    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with db_transaction(current_app.config.get("DATABASE_PATH"), immediate=True) as conn:
            resolved, outcome = resolve_sync_conflict_for_student(
                conn, event_id.strip(), student_id, resolution, now_iso
            )
    except sqlite3.Error:
        return error_response("Database error while resolving sync conflict", 500)

    if outcome == "invalid_resolution":
        return error_response(
            "'resolution' must be one of: keep_server, accept_client, dismiss", 400
        )
    if outcome == "not_found":
        return error_response("Sync event not found", 404)
    if outcome == "forbidden":
        return error_response("Sync event belongs to another student", 403)
    if outcome == "not_conflict":
        return error_response("Sync event is not currently in conflict state", 409)

    invalidate_insights_cache(student_id)
    return jsonify({"status": "success", "event": resolved}), 200


@sync_bp.route("/sync/retryable", methods=["GET"])
@require_auth()
def list_retryable_sync_events():
    """List bounded retryable sync events for the authenticated student."""
    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None and (
        not isinstance(raw_student_id, str) or not raw_student_id.strip()
    ):
        return error_response("'student_id' must be a non-empty string", 400)
    student_id, auth_err = resolve_authorized_student_id(
        raw_student_id.strip() if isinstance(raw_student_id, str) else None
    )
    if auth_err:
        return auth_err

    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)

    limit = 20
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > 100:
            return error_response("'limit' cannot exceed 100", 400)

    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            payload = list_retryable_events_for_student(
                conn, student_id, page=page, limit=limit
            )
    except sqlite3.Error:
        return error_response("Database error while listing retryable events", 500)

    return jsonify({"status": "success", "student_id": student_id, **payload}), 200


@sync_bp.route("/sync", methods=["POST"])
@require_auth()
def sync_events():
    """Process batched offline events with durable lifecycle and savepoint safety."""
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

    events = data.get("events")
    if not isinstance(events, list) or len(events) == 0:
        return error_response("'events' must be a non-empty array", 400)

    for raw_event in events:
        if isinstance(raw_event, dict) and raw_event.get("student_id") is not None:
            evt_sid = str(raw_event.get("student_id")).strip()
            if evt_sid and evt_sid != student_id:
                _, evt_auth_err = resolve_authorized_student_id(evt_sid)
                if evt_auth_err:
                    return evt_auth_err

    max_batch_size = int(current_app.config.get("MAX_SYNC_BATCH_SIZE", 1000))
    if len(events) > max_batch_size:
        return error_response(
            f"Batch size {len(events)} exceeds maximum limit of {max_batch_size} events",
            413,
        )

    client_batch_id = data.get("client_batch_id")
    if client_batch_id is not None:
        if not isinstance(client_batch_id, str) or not client_batch_id.strip():
            return error_response("'client_batch_id' must be a non-empty string", 400)
        client_batch_id = client_batch_id.strip()
        try:
            with db_session(current_app.config.get("DATABASE_PATH")) as conn:
                cached_batch = find_cached_batch_by_client_id(
                    conn, student_id, client_batch_id
                )
        except sqlite3.Error:
            return error_response("Database error while checking sync batch", 500)
        if cached_batch is not None:
            return (
                jsonify(
                    {
                        "status": cached_batch["overall_status"],
                        "batch_id": cached_batch["batch_id"],
                        "idempotent_replay": True,
                        "batch": cached_batch,
                        "applied_event_ids": [],
                        "skipped_duplicate_ids": [],
                        "rejected_events": [],
                        "conflicts": [],
                        "event_results": [],
                    }
                ),
                200,
            )

    sync_start = time.perf_counter()

    max_retries = max(1, int(current_app.config.get("MAX_SYNC_EVENT_RETRIES", 3)))
    now_iso = datetime.now(timezone.utc).isoformat()

    applied_event_ids = []
    skipped_duplicate_ids = []
    rejected_events = []
    conflicts = []
    event_results = []

    seen_in_batch = {}
    candidates = []
    referenced_lesson_ids = []

    for idx, raw_event in enumerate(events):
        raw_event_id = raw_event.get("event_id") if isinstance(raw_event, dict) else None
        validated, validation_err = _validate_event_shape(raw_event)
        if validation_err:
            rejected_events.append(
                {"index": idx, "event_id": raw_event_id, "reason": validation_err}
            )
            event_results.append(
                build_event_result(
                    raw_event_id, "rejected", retryable=False, attempts=1, rejection_reason=validation_err
                )
            )
            continue

        event_id = validated["event_id"]
        if event_id in seen_in_batch:
            prev = seen_in_batch[event_id]
            if prev["payload_hash"] == validated["payload_hash"]:
                skipped_duplicate_ids.append(event_id)
                event_results.append(
                    build_event_result(event_id, "duplicate", already_processed=True, attempts=1)
                )
            else:
                reason = "Conflicting payload for repeated event_id in batch"
                conflicts.append(
                    {
                        "event_id": event_id,
                        "reason": reason,
                        "resolution": "preserved_first_event",
                    }
                )
                event_results.append(
                    build_event_result(event_id, "conflict", attempts=1, conflict_reason=reason)
                )
            continue
        seen_in_batch[event_id] = validated

        parsed_payload, ref_lesson_id, payload_err = _validate_entity_payload(
            validated["entity_type"], validated["entity_id"], validated["payload"]
        )
        if payload_err:
            rejected_events.append(
                {"index": idx, "event_id": event_id, "reason": payload_err}
            )
            event_results.append(
                build_event_result(
                    event_id, "rejected", retryable=False, attempts=1, rejection_reason=payload_err
                )
            )
            continue

        if ref_lesson_id is not None:
            referenced_lesson_ids.append(ref_lesson_id)

        candidates.append(
            {
                "index": idx,
                "event": validated,
                "parsed_payload": parsed_payload,
                "ref_lesson_id": ref_lesson_id,
            }
        )

    if candidates:
        try:
            conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
            try:
                existing_events = _fetch_existing_events(
                    conn, [c["event"]["event_id"] for c in candidates]
                )
                valid_lesson_ids = (
                    _fetch_valid_lesson_ids(conn, referenced_lesson_ids)
                    if referenced_lesson_ids
                    else set()
                )
                progress_lesson_ids = [
                    c["parsed_payload"]["lesson_id"]
                    for c in candidates
                    if c["event"]["entity_type"] == "learning_progress"
                ]
                existing_progress_ts = (
                    _fetch_existing_progress_timestamps(conn, student_id, progress_lesson_ids)
                    if progress_lesson_ids
                    else {}
                )

                ready_items = []
                retryable_items = []
                conflict_event_rows = []

                for item in candidates:
                    ev = item["event"]
                    event_id = ev["event_id"]
                    if event_id in existing_events:
                        stored = existing_events[event_id]
                        if stored["student_id"] != student_id:
                            reason = "event_id belongs to another student"
                            conflicts.append(
                                {
                                    "event_id": event_id,
                                    "reason": reason,
                                    "resolution": "preserved_server_state",
                                }
                            )
                            event_results.append(
                                build_event_result(
                                    event_id, "conflict", attempts=stored["processing_attempts"], conflict_reason=reason
                                )
                            )
                            continue

                        if stored["lifecycle_state"] == "retryable":
                            if stored["processing_attempts"] >= max_retries:
                                reason = "Maximum retry attempts exceeded"
                                rejected_events.append(
                                    {"index": item["index"], "event_id": event_id, "reason": reason}
                                )
                                event_results.append(
                                    build_event_result(
                                        event_id, "rejected", retryable=False, attempts=stored["processing_attempts"], rejection_reason=reason
                                    )
                                )
                            else:
                                retryable_items.append(item)
                            continue

                        if stored["lifecycle_state"] == "rejected":
                            reason = "Event permanently rejected after earlier failure"
                            rejected_events.append(
                                {"index": item["index"], "event_id": event_id, "reason": reason}
                            )
                            event_results.append(
                                build_event_result(
                                    event_id, "rejected", retryable=False, attempts=stored["processing_attempts"], rejection_reason=reason
                                )
                            )
                            continue

                        stored_hash = stored["payload_hash"] or compute_event_payload_hash(
                            stored["entity_type"],
                            stored["entity_id"],
                            json.loads(stored["payload_json"] or "{}"),
                        )
                        if stored_hash == ev["payload_hash"]:
                            skipped_duplicate_ids.append(event_id)
                            event_results.append(
                                build_event_result(
                                    event_id, "duplicate", already_processed=True, attempts=stored["processing_attempts"]
                                )
                            )
                        else:
                            reason = "Conflicting payload for existing event_id"
                            conflicts.append(
                                {
                                    "event_id": event_id,
                                    "reason": reason,
                                    "resolution": "preserved_server_state",
                                }
                            )
                            event_results.append(
                                build_event_result(
                                    event_id, "conflict", attempts=stored["processing_attempts"], conflict_reason=reason
                                )
                            )
                        continue

                    ref_lid = item["ref_lesson_id"]
                    if ref_lid is not None and ref_lid not in valid_lesson_ids:
                        reason = f"Referenced lesson_id {ref_lid} does not exist"
                        rejected_events.append(
                            {
                                "index": item["index"],
                                "event_id": event_id,
                                "reason": reason,
                            }
                        )
                        event_results.append(
                            build_event_result(
                                event_id, "rejected", retryable=False, attempts=1, rejection_reason=reason
                            )
                        )
                        continue

                    if ev["entity_type"] == "learning_progress":
                        lid = item["parsed_payload"]["lesson_id"]
                        server_ts = existing_progress_ts.get(lid)
                        if server_ts and _parse_iso_dt(ev["client_timestamp"]) < _parse_iso_dt(server_ts):
                            reason = "Stale client_timestamp older than server progress"
                            conflicts.append(
                                {
                                    "event_id": event_id,
                                    "lesson_id": lid,
                                    "reason": reason,
                                    "resolution": "preserved_server_state",
                                }
                            )
                            event_results.append(
                                build_event_result(
                                    event_id, "conflict", attempts=1, conflict_reason=reason
                                )
                            )
                            conflict_event_rows.append(
                                (
                                    event_id,
                                    student_id,
                                    ev["event_type"],
                                    ev["entity_type"],
                                    ev["entity_id"],
                                    json.dumps(ev["payload"]),
                                    ev["payload_hash"],
                                    ev["client_timestamp"],
                                    now_iso,
                                    now_iso,
                                    reason,
                                )
                            )
                            continue

                    ready_items.append(item)

                if conflict_event_rows:
                    conn.execute("BEGIN IMMEDIATE;")
                    conn.executemany(
                        """
                        INSERT OR IGNORE INTO activity_events (
                            event_id, student_id, event_type, entity_type,
                            entity_id, payload_json, payload_hash, client_timestamp,
                            sync_status, lifecycle_state, processing_attempts,
                            received_at, last_attempt_at, conflict_reason
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'conflict', 'conflict', 1, ?, ?, ?);
                        """,
                        conflict_event_rows,
                    )
                    conn.commit()

                if retryable_items:
                    conn.execute("BEGIN IMMEDIATE;")
                    try:
                        r_app, r_skip, r_rej, r_conf, r_res = _sync_with_savepoints(
                            conn, student_id, retryable_items, now_iso, max_retries
                        )
                        conn.commit()
                    except Exception:
                        if conn.in_transaction:
                            conn.rollback()
                        raise
                    applied_event_ids.extend(r_app)
                    skipped_duplicate_ids.extend(r_skip)
                    rejected_events.extend(r_rej)
                    conflicts.extend(r_conf)
                    event_results.extend(r_res)

                if ready_items:
                    activity_rows = []
                    progress_rows = []
                    note_rows = []
                    quiz_rows = []

                    for item in ready_items:
                        ev = item["event"]
                        event_id = ev["event_id"]
                        activity_rows.append(
                            (
                                event_id,
                                student_id,
                                ev["event_type"],
                                ev["entity_type"],
                                ev["entity_id"],
                                json.dumps(ev["payload"]),
                                ev["payload_hash"],
                                ev["client_timestamp"],
                                now_iso,
                                now_iso,
                                now_iso,
                            )
                        )
                        if ev["entity_type"] == "learning_progress":
                            p = item["parsed_payload"]
                            progress_rows.append(
                                (
                                    student_id,
                                    p["lesson_id"],
                                    p["status"],
                                    p["completion_percent"],
                                    ev["client_timestamp"],
                                    event_id,
                                )
                            )
                        elif ev["entity_type"] == "notes":
                            p = item["parsed_payload"]
                            note_rows.append(
                                (
                                    student_id,
                                    p["lesson_id"],
                                    p["title"],
                                    p["body"],
                                    p["language"],
                                    event_id,
                                )
                            )
                        elif ev["entity_type"] == "quiz_attempts":
                            p = item["parsed_payload"]
                            quiz_rows.append(
                                (
                                    student_id,
                                    p["lesson_id"],
                                    p.get("quiz_id"),
                                    p["score"],
                                    p["total_questions"],
                                    p.get("answers_json"),
                                    ev["client_timestamp"],
                                    event_id,
                                )
                            )

                    try:
                        conn.execute("BEGIN IMMEDIATE;")
                        conn.executemany(
                            """
                            INSERT INTO activity_events (
                                event_id, student_id, event_type, entity_type,
                                entity_id, payload_json, payload_hash, client_timestamp,
                                sync_status, lifecycle_state, processing_attempts,
                                received_at, last_attempt_at, processed_at
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'synced', 'processed', 1, ?, ?, ?);
                            """,
                            activity_rows,
                        )
                        if progress_rows:
                            conn.executemany(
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
                                progress_rows,
                            )
                        if note_rows:
                            conn.executemany(
                                """
                                INSERT INTO notes (
                                    student_id, lesson_id, title, body, language, sync_event_id
                                )
                                VALUES (?, ?, ?, ?, ?, ?);
                                """,
                                note_rows,
                            )
                        if quiz_rows:
                            conn.executemany(
                                """
                                INSERT INTO quiz_attempts (
                                    student_id, lesson_id, quiz_id, score, total_questions,
                                    answers_json, attempted_at, sync_event_id
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                ON CONFLICT(sync_event_id) DO NOTHING;
                                """,
                                quiz_rows,
                            )
                        conn.commit()
                        for item in ready_items:
                            eid = item["event"]["event_id"]
                            applied_event_ids.append(eid)
                            event_results.append(
                                build_event_result(eid, "processed", newly_processed=True, attempts=1)
                            )
                    except sqlite3.IntegrityError:
                        if conn.in_transaction:
                            conn.rollback()
                        conn.execute("BEGIN IMMEDIATE;")
                        try:
                            sp_app, sp_skip, sp_rej, sp_conf, sp_res = _sync_with_savepoints(
                                conn, student_id, ready_items, now_iso, max_retries
                            )
                            conn.commit()
                        except Exception:
                            if conn.in_transaction:
                                conn.rollback()
                            raise
                        applied_event_ids.extend(sp_app)
                        skipped_duplicate_ids.extend(sp_skip)
                        rejected_events.extend(sp_rej)
                        conflicts.extend(sp_conf)
                        event_results.extend(sp_res)
            finally:
                conn.close()
        except sqlite3.Error:
            return error_response("Database error during sync", 500)

    overall_status = (
        "partial"
        if (rejected_events or conflicts) and (applied_event_ids or skipped_duplicate_ids)
        else (
            "conflict"
            if conflicts and not applied_event_ids and not skipped_duplicate_ids and not rejected_events
            else (
                "error"
                if rejected_events and not applied_event_ids and not skipped_duplicate_ids
                else "success"
            )
        )
    )
    http_status = 400 if overall_status == "error" else 200
    invalidate_insights_cache(student_id)
    duration_ms = (time.perf_counter() - sync_start) * 1000.0
    batch_id = None
    try:
        batch_rec = record_sync_batch(
            current_app.config.get("DATABASE_PATH"),
            student_id=student_id,
            total_events=len(events),
            applied_count=len(applied_event_ids),
            duplicate_count=len(skipped_duplicate_ids),
            conflict_count=len(conflicts),
            rejected_count=len(rejected_events),
            overall_status=overall_status,
            duration_ms=duration_ms,
            client_batch_id=client_batch_id,
        )
        batch_id = batch_rec["batch_id"]
    except sqlite3.Error:
        current_app.logger.exception(
            "Sync events were processed but batch history could not be recorded"
        )
        return error_response(
            "Sync events were processed, but batch history could not be recorded",
            500,
        )

    return (
        jsonify(
            {
                "status": overall_status,
                "batch_id": batch_id,
                "idempotent_replay": False,
                "applied_event_ids": applied_event_ids,
                "skipped_duplicate_ids": skipped_duplicate_ids,
                "rejected_events": rejected_events,
                "conflicts": conflicts,
                "event_results": event_results,
            }
        ),
        http_status,
    )


@sync_bp.route("/sync/batches", methods=["GET"])
@require_auth()
def list_sync_batches_route():
    """List paginated sync batch history for the authenticated student."""
    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None and (
        not isinstance(raw_student_id, str) or not raw_student_id.strip()
    ):
        return error_response("'student_id' must be a non-empty string", 400)
    student_id, auth_err = resolve_authorized_student_id(
        raw_student_id.strip() if isinstance(raw_student_id, str) else None
    )
    if auth_err:
        return auth_err

    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)

    limit = 20
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > 100:
            return error_response("'limit' cannot exceed 100", 400)

    status = request.args.get("status")
    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            payload = list_student_sync_batches(
                conn, student_id, status=status, page=page, limit=limit
            )
    except ValueError as exc:
        return error_response(str(exc), 400)
    except sqlite3.Error:
        return error_response("Database error while listing sync batches", 500)

    return jsonify({"status": "success", "student_id": student_id, **payload}), 200


@sync_bp.route("/sync/batches/<batch_id>", methods=["GET"])
@require_auth()
def get_sync_batch_route(batch_id):
    """Retrieve one sync batch record enforcing student ownership."""
    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err
    acc = getattr(g, "auth_account", None)
    is_admin = bool(acc and acc.get("role") == "admin")

    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            batch, outcome = get_sync_batch_detail(
                conn, batch_id.strip(), student_id, is_admin=is_admin
            )
    except sqlite3.Error:
        return error_response("Database error while retrieving sync batch", 500)

    if outcome == "not_found":
        return error_response("Sync batch not found", 404)
    if outcome == "forbidden":
        return error_response("Sync batch belongs to another student", 403)
    return jsonify({"status": "success", "batch": batch}), 200


@sync_bp.route("/sync/diagnostics", methods=["GET"])
@require_auth(roles=["admin"])
def sync_diagnostics_route():
    """Return aggregate operational sync diagnostics (admin only)."""
    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            diagnostics = get_sync_operational_diagnostics(conn)
    except sqlite3.Error:
        return error_response("Database error while computing sync diagnostics", 500)
    return jsonify({"status": "success", "diagnostics": diagnostics}), 200
