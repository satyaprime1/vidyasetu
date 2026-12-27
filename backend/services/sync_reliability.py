"""Durable synchronization helpers for retry tracking and event status lookup."""

import json


def upsert_retryable_event(
    conn,
    event_id,
    student_id,
    event_type,
    entity_type,
    entity_id,
    payload,
    payload_hash,
    client_timestamp,
    now_iso,
    error_code,
    max_retries=3,
):
    """Persist or update a failed retryable event with bounded retry tracking."""
    existing = conn.execute(
        "SELECT processing_attempts, received_at FROM activity_events WHERE event_id = ?;",
        (event_id,),
    ).fetchone()

    attempts = (existing["processing_attempts"] if existing else 0) + 1
    received_at = (existing["received_at"] if existing and existing["received_at"] else now_iso)
    next_state = "retryable" if attempts < max_retries else "rejected"
    final_err = error_code if next_state == "retryable" else "MAX_RETRIES_EXCEEDED"

    if existing is None:
        conn.execute(
            """
            INSERT INTO activity_events (
                event_id, student_id, event_type, entity_type, entity_id,
                payload_json, payload_hash, client_timestamp, sync_status,
                lifecycle_state, processing_attempts, received_at,
                last_attempt_at, last_error_code
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?);
            """,
            (
                event_id,
                student_id,
                event_type,
                entity_type,
                entity_id,
                json.dumps(payload),
                payload_hash,
                client_timestamp,
                next_state,
                attempts,
                received_at,
                now_iso,
                final_err,
            ),
        )
    else:
        conn.execute(
            """
            UPDATE activity_events
            SET lifecycle_state = ?,
                processing_attempts = ?,
                last_attempt_at = ?,
                last_error_code = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE event_id = ?;
            """,
            (next_state, attempts, now_iso, final_err, event_id),
        )

    return next_state, attempts, (next_state == "retryable")


def fetch_event_status_for_student(conn, event_id, student_id):
    """Return persisted lifecycle metadata for an event owned by student_id."""
    row = conn.execute(
        """
        SELECT event_id, student_id, event_type, entity_type, entity_id,
               payload_hash, sync_status, lifecycle_state, processing_attempts,
               received_at, last_attempt_at, processed_at, last_error_code, conflict_reason
        FROM activity_events
        WHERE event_id = ?;
        """,
        (event_id,),
    ).fetchone()
    if row is None:
        return None, "not_found"
    if row["student_id"] != student_id:
        return None, "forbidden"
    return dict(row), "ok"


VALID_CONFLICT_RESOLUTIONS = frozenset({"keep_server", "accept_client", "dismiss"})


def list_student_sync_conflicts(conn, student_id, page=1, limit=20):
    """Return paginated unresolved sync conflict events owned by student_id."""
    offset = (page - 1) * limit
    total = conn.execute(
        "SELECT COUNT(*) FROM activity_events WHERE student_id = ? AND sync_status = 'conflict';",
        (student_id,),
    ).fetchone()[0]
    rows = conn.execute(
        """
        SELECT event_id, student_id, event_type, entity_type, entity_id,
               payload_hash, sync_status, lifecycle_state, processing_attempts,
               client_timestamp, received_at, last_attempt_at, conflict_reason
        FROM activity_events
        WHERE student_id = ? AND sync_status = 'conflict'
        ORDER BY last_attempt_at DESC, id DESC
        LIMIT ? OFFSET ?;
        """,
        (student_id, limit, offset),
    ).fetchall()
    return {
        "conflicts": [dict(r) for r in rows],
        "page": page,
        "limit": limit,
        "total_conflicts": int(total),
    }


def resolve_sync_conflict_for_student(conn, event_id, student_id, resolution, now_iso):
    """Resolve an ambiguous sync conflict deterministically under manual review."""
    if resolution not in VALID_CONFLICT_RESOLUTIONS:
        return None, "invalid_resolution"

    row = conn.execute(
        "SELECT * FROM activity_events WHERE event_id = ?;", (event_id,)
    ).fetchone()
    if row is None:
        return None, "not_found"
    if row["student_id"] != student_id:
        return None, "forbidden"
    if row["sync_status"] != "conflict":
        return None, "not_conflict"

    next_sync_status = "synced" if resolution in ("keep_server", "accept_client") else "conflict"
    next_lifecycle = "processed" if resolution in ("keep_server", "accept_client") else "rejected"
    prior_reason = row["conflict_reason"] or ""
    resolution_note = f"{prior_reason} [resolved:{resolution}@{now_iso}]".strip()

    conn.execute(
        """
        UPDATE activity_events
        SET sync_status = ?,
            lifecycle_state = ?,
            processed_at = ?,
            conflict_reason = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE event_id = ?;
        """,
        (next_sync_status, next_lifecycle, now_iso, resolution_note, event_id),
    )
    updated = conn.execute(
        """
        SELECT event_id, student_id, event_type, entity_type, entity_id,
               sync_status, lifecycle_state, processed_at, conflict_reason
        FROM activity_events
        WHERE event_id = ?;
        """,
        (event_id,),
    ).fetchone()
    return dict(updated), "ok"


def list_retryable_events_for_student(conn, student_id, page=1, limit=20):
    """Return paginated retryable sync events owned by student_id."""
    offset = (page - 1) * limit
    total = conn.execute(
        "SELECT COUNT(*) FROM activity_events WHERE student_id = ? AND lifecycle_state = 'retryable';",
        (student_id,),
    ).fetchone()[0]
    rows = conn.execute(
        """
        SELECT event_id, student_id, event_type, entity_type, entity_id,
               lifecycle_state, processing_attempts, last_attempt_at, last_error_code
        FROM activity_events
        WHERE student_id = ? AND lifecycle_state = 'retryable'
        ORDER BY last_attempt_at DESC, id DESC
        LIMIT ? OFFSET ?;
        """,
        (student_id, limit, offset),
    ).fetchall()
    return {
        "retryable_events": [dict(r) for r in rows],
        "page": page,
        "limit": limit,
        "total_retryable": int(total),
    }
