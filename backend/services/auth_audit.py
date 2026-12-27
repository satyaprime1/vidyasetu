"""Authentication and authorization audit event persistence."""

from datetime import datetime, timezone
import json
from flask import g, has_request_context
from database import db_session, db_transaction


def record_auth_event(
    db_path,
    event_type,
    success,
    account_id=None,
    student_id=None,
    metadata=None,
    conn=None,
):
    """Persist a sanitized authentication audit event (never storing secrets/tokens)."""
    request_id = None
    if has_request_context():
        request_id = getattr(g, "request_id", None)

    now_iso = datetime.now(timezone.utc).isoformat()
    metadata_json = json.dumps(metadata, sort_keys=True) if metadata else None

    sql = """
        INSERT INTO auth_audit_events (
            account_id, student_id, event_type, success, request_id, metadata_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """
    params = (
        account_id,
        student_id,
        event_type,
        1 if success else 0,
        request_id,
        metadata_json,
        now_iso,
    )

    if conn is not None:
        conn.execute(sql, params)
        return

    with db_transaction(db_path, immediate=True) as tx_conn:
        tx_conn.execute(sql, params)


def list_auth_audit_events(db_path, account_id=None, event_type=None, limit=50):
    """Return recent authentication audit events for verification and diagnostics."""
    clauses = []
    params = []
    if account_id is not None:
        clauses.append("account_id = ?")
        params.append(account_id)
    if event_type is not None:
        clauses.append("event_type = ?")
        params.append(event_type)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(int(limit))

    with db_session(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT id, account_id, student_id, event_type, success, request_id, metadata_json, created_at
            FROM auth_audit_events
            {where_sql}
            ORDER BY id DESC
            LIMIT ?;
            """,
            params,
        ).fetchall()
    return [dict(r) for r in rows]
