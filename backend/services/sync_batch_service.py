"""Sync batch tracking, idempotent client_batch_id replay, and operational diagnostics."""

from datetime import datetime, timezone
import json
import uuid
from flask import g, has_request_context
from database import db_transaction

VALID_BATCH_STATUSES = frozenset({"success", "partial", "conflict", "error"})


def find_cached_batch_by_client_id(conn, student_id, client_batch_id):
    """Return prior sync batch record if student_id + client_batch_id was already recorded."""
    if not client_batch_id:
        return None
    row = conn.execute(
        """
        SELECT batch_id, student_id, client_batch_id, total_events,
               applied_count, duplicate_count, conflict_count, rejected_count,
               overall_status, duration_ms, request_id, created_at
        FROM sync_batches
        WHERE student_id = ? AND client_batch_id = ?;
        """,
        (student_id, client_batch_id),
    ).fetchone()
    return dict(row) if row else None


def _insert_sync_batch_row(
    conn,
    batch_id,
    student_id,
    client_batch_id,
    total_events,
    applied_count,
    duplicate_count,
    conflict_count,
    rejected_count,
    overall_status,
    duration_ms,
    request_id,
    now_iso,
):
    if client_batch_id:
        existing = find_cached_batch_by_client_id(conn, student_id, client_batch_id)
        if existing is not None:
            return existing

    conn.execute(
        """
        INSERT INTO sync_batches (
            batch_id, student_id, client_batch_id, total_events,
            applied_count, duplicate_count, conflict_count, rejected_count,
            overall_status, duration_ms, request_id, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            batch_id,
            student_id,
            client_batch_id,
            int(total_events),
            int(applied_count),
            int(duplicate_count),
            int(conflict_count),
            int(rejected_count),
            overall_status,
            round(float(duration_ms), 3),
            request_id,
            now_iso,
        ),
    )
    row = conn.execute(
        "SELECT * FROM sync_batches WHERE batch_id = ?;", (batch_id,)
    ).fetchone()
    return dict(row)


def record_sync_batch(
    db_path,
    student_id,
    total_events,
    applied_count,
    duplicate_count,
    conflict_count,
    rejected_count,
    overall_status,
    duration_ms=0.0,
    client_batch_id=None,
    conn=None,
):
    """Persist a completed sync batch summary in SQLite (reusing conn when atomic)."""
    batch_id = f"batch_{uuid.uuid4().hex}"
    now_iso = datetime.now(timezone.utc).isoformat()
    request_id = getattr(g, "request_id", None) if has_request_context() else None

    if conn is not None:
        return _insert_sync_batch_row(
            conn,
            batch_id,
            student_id,
            client_batch_id,
            total_events,
            applied_count,
            duplicate_count,
            conflict_count,
            rejected_count,
            overall_status,
            duration_ms,
            request_id,
            now_iso,
        )

    with db_transaction(db_path, immediate=True) as owned_conn:
        return _insert_sync_batch_row(
            owned_conn,
            batch_id,
            student_id,
            client_batch_id,
            total_events,
            applied_count,
            duplicate_count,
            conflict_count,
            rejected_count,
            overall_status,
            duration_ms,
            request_id,
            now_iso,
        )


def list_student_sync_batches(conn, student_id, status=None, page=1, limit=20):
    """List paginated sync batch history for a student."""
    if status is not None and status not in VALID_BATCH_STATUSES:
        raise ValueError("Invalid batch status filter")

    offset = (page - 1) * limit
    where = "student_id = ?"
    params = [student_id]
    if status is not None:
        where += " AND overall_status = ?"
        params.append(status)

    total = conn.execute(
        f"SELECT COUNT(*) FROM sync_batches WHERE {where};", params
    ).fetchone()[0]
    rows = conn.execute(
        f"""
        SELECT batch_id, student_id, client_batch_id, total_events,
               applied_count, duplicate_count, conflict_count, rejected_count,
               overall_status, duration_ms, request_id, created_at
        FROM sync_batches
        WHERE {where}
        ORDER BY created_at DESC, id DESC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()
    return {
        "batches": [dict(r) for r in rows],
        "page": page,
        "limit": limit,
        "total_batches": int(total),
    }


def get_sync_batch_detail(conn, batch_id, student_id, is_admin=False):
    """Return one sync batch record enforcing student ownership."""
    row = conn.execute(
        """
        SELECT batch_id, student_id, client_batch_id, total_events,
               applied_count, duplicate_count, conflict_count, rejected_count,
               overall_status, duration_ms, request_id, created_at
        FROM sync_batches
        WHERE batch_id = ?;
        """,
        (batch_id,),
    ).fetchone()
    if row is None:
        return None, "not_found"
    if not is_admin and row["student_id"] != student_id:
        return None, "forbidden"
    return dict(row), "ok"


def get_sync_operational_diagnostics(conn):
    """Aggregate operational sync health across batches and activity_events (admin only)."""
    batch_row = conn.execute(
        """
        SELECT
            COUNT(*) AS total_batches,
            SUM(CASE WHEN overall_status = 'success' THEN 1 ELSE 0 END) AS success_batches,
            SUM(CASE WHEN overall_status = 'partial' THEN 1 ELSE 0 END) AS partial_batches,
            SUM(CASE WHEN overall_status = 'conflict' THEN 1 ELSE 0 END) AS conflict_batches,
            SUM(CASE WHEN overall_status = 'error' THEN 1 ELSE 0 END) AS error_batches,
            COALESCE(AVG(duration_ms), 0.0) AS avg_batch_duration_ms
        FROM sync_batches;
        """
    ).fetchone()

    event_row = conn.execute(
        """
        SELECT
            COUNT(*) AS total_events,
            SUM(CASE WHEN lifecycle_state = 'processed' THEN 1 ELSE 0 END) AS processed_events,
            SUM(CASE WHEN lifecycle_state = 'retryable' THEN 1 ELSE 0 END) AS retryable_events,
            SUM(CASE WHEN sync_status = 'conflict' THEN 1 ELSE 0 END) AS unresolved_conflicts,
            SUM(CASE WHEN lifecycle_state = 'rejected' THEN 1 ELSE 0 END) AS rejected_events
        FROM activity_events;
        """
    ).fetchone()

    return {
        "batches": {
            "total_batches": int(batch_row["total_batches"] or 0),
            "success_batches": int(batch_row["success_batches"] or 0),
            "partial_batches": int(batch_row["partial_batches"] or 0),
            "conflict_batches": int(batch_row["conflict_batches"] or 0),
            "error_batches": int(batch_row["error_batches"] or 0),
            "avg_batch_duration_ms": round(float(batch_row["avg_batch_duration_ms"] or 0.0), 3),
        },
        "events": {
            "total_events": int(event_row["total_events"] or 0),
            "processed_events": int(event_row["processed_events"] or 0),
            "retryable_events": int(event_row["retryable_events"] or 0),
            "unresolved_conflicts": int(event_row["unresolved_conflicts"] or 0),
            "rejected_events": int(event_row["rejected_events"] or 0),
        },
    }
