"""Conflict-safe, bulk-optimized batch synchronization route for VidyaSetu."""

import json
import sqlite3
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
    """Bulk-fetch already-synced event records in chunked IN queries."""
    existing = {}
    unique_ids = list(dict.fromkeys(event_ids))
    for chunk in _chunked(unique_ids):
        placeholders = ",".join("?" for _ in chunk)
        rows = conn.execute(
            f"SELECT event_id, entity_type, entity_id, payload_json "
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

    return {}, None, None


def _sync_with_savepoints(conn, student_id, candidates):
    """Fallback per-event savepoint path used if bulk insert hits a concurrent IntegrityError."""
    applied_ids = []
    skipped_ids = []
    rejected = []

    for item in candidates:
        idx = item["index"]
        ev = item["event"]
        event_id = ev["event_id"]
        sp = f"sp_event_{idx}"
        conn.execute(f"SAVEPOINT {sp};")
        try:
            if conn.execute(
                "SELECT 1 FROM activity_events WHERE event_id = ?;", (event_id,)
            ).fetchone():
                conn.execute(f"RELEASE SAVEPOINT {sp};")
                skipped_ids.append(event_id)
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
                    ev["event_type"],
                    ev["entity_type"],
                    ev["entity_id"],
                    json.dumps(ev["payload"]),
                    ev["client_timestamp"],
                ),
            )
            if ev["entity_type"] == "learning_progress":
                p = item["parsed_payload"]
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
                        p["lesson_id"],
                        p["status"],
                        p["completion_percent"],
                        ev["client_timestamp"],
                        event_id,
                    ),
                )
            elif ev["entity_type"] == "notes":
                p = item["parsed_payload"]
                conn.execute(
                    """
                    INSERT INTO notes (
                        student_id, lesson_id, title, body, language, sync_event_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        student_id,
                        p["lesson_id"],
                        p["title"],
                        p["body"],
                        p["language"],
                        event_id,
                    ),
                )
            conn.execute(f"RELEASE SAVEPOINT {sp};")
            applied_ids.append(event_id)
        except sqlite3.Error as exc:
            conn.execute(f"ROLLBACK TO SAVEPOINT {sp};")
            conn.execute(f"RELEASE SAVEPOINT {sp};")
            rejected.append({"index": idx, "event_id": event_id, "reason": f"Database error: {exc}"})

    return applied_ids, skipped_ids, rejected


@sync_bp.route("/sync", methods=["POST"])
def sync_events():
    """Process batched offline events with bulk SQLite operations and savepoint fallback."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, err = require_non_empty_str(data, "student_id")
    if err:
        return error_response(err, 400)

    events = data.get("events")
    if not isinstance(events, list) or len(events) == 0:
        return error_response("'events' must be a non-empty array", 400)

    max_batch_size = int(current_app.config.get("MAX_SYNC_BATCH_SIZE", 1000))
    if len(events) > max_batch_size:
        return error_response(
            f"Batch size {len(events)} exceeds maximum limit of {max_batch_size} events",
            413,
        )

    applied_event_ids = []
    skipped_duplicate_ids = []
    rejected_events = []
    conflicts = []

    # Step 1: In-memory shape + payload validation and intra-batch duplicate/conflict detection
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
            continue

        event_id = validated["event_id"]
        if event_id in seen_in_batch:
            prev = seen_in_batch[event_id]
            if (
                prev["entity_type"] == validated["entity_type"]
                and prev["entity_id"] == validated["entity_id"]
                and prev["payload"] == validated["payload"]
            ):
                skipped_duplicate_ids.append(event_id)
            else:
                conflicts.append(
                    {
                        "event_id": event_id,
                        "reason": "Conflicting payload for repeated event_id in batch",
                        "resolution": "preserved_first_event",
                    }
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
                conflict_event_rows = []
                for item in candidates:
                    ev = item["event"]
                    event_id = ev["event_id"]
                    if event_id in existing_events:
                        stored = existing_events[event_id]
                        stored_payload = json.loads(stored["payload_json"] or "{}")
                        if (
                            stored["entity_type"] == ev["entity_type"]
                            and stored["entity_id"] == ev["entity_id"]
                            and stored_payload == ev["payload"]
                        ):
                            skipped_duplicate_ids.append(event_id)
                        else:
                            conflicts.append(
                                {
                                    "event_id": event_id,
                                    "reason": "Conflicting payload for existing event_id",
                                    "resolution": "preserved_server_state",
                                }
                            )
                        continue
                    ref_lid = item["ref_lesson_id"]
                    if ref_lid is not None and ref_lid not in valid_lesson_ids:
                        rejected_events.append(
                            {
                                "index": item["index"],
                                "event_id": event_id,
                                "reason": f"Referenced lesson_id {ref_lid} does not exist",
                            }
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
                            conflict_event_rows.append(
                                (
                                    event_id,
                                    student_id,
                                    ev["event_type"],
                                    ev["entity_type"],
                                    ev["entity_id"],
                                    json.dumps(ev["payload"]),
                                    ev["client_timestamp"],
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
                            entity_id, payload_json, client_timestamp, sync_status, conflict_reason
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, 'conflict', ?);
                        """,
                        conflict_event_rows,
                    )
                    conn.commit()

                if ready_items:
                    activity_rows = []
                    progress_rows = []
                    note_rows = []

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
                                ev["client_timestamp"],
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

                    try:
                        conn.execute("BEGIN IMMEDIATE;")
                        conn.executemany(
                            """
                            INSERT INTO activity_events (
                                event_id, student_id, event_type, entity_type,
                                entity_id, payload_json, client_timestamp, sync_status
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, 'synced');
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
                        conn.commit()
                        applied_event_ids.extend(
                            item["event"]["event_id"] for item in ready_items
                        )
                    except sqlite3.IntegrityError:
                        if conn.in_transaction:
                            conn.rollback()
                        # Concurrent insert race: fall back to per-event savepoints.
                        conn.execute("BEGIN IMMEDIATE;")
                        try:
                            sp_applied, sp_skipped, sp_rejected = _sync_with_savepoints(
                                conn, student_id, ready_items
                            )
                            conn.commit()
                        except Exception:
                            if conn.in_transaction:
                                conn.rollback()
                            raise
                        applied_event_ids.extend(sp_applied)
                        skipped_duplicate_ids.extend(sp_skipped)
                        rejected_events.extend(sp_rejected)
            finally:
                conn.close()
        except sqlite3.Error as exc:
            return error_response(f"Database error during sync: {exc}", 500)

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

    return (
        jsonify(
            {
                "status": overall_status,
                "applied_event_ids": applied_event_ids,
                "skipped_duplicate_ids": skipped_duplicate_ids,
                "rejected_events": rejected_events,
                "conflicts": conflicts,
            }
        ),
        http_status,
    )
