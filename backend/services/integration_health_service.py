"""Persistent Integration Health and Failure Tracking service."""

from datetime import datetime, timezone
from database import db_session, db_transaction

VALID_INTEGRATION_STATUSES = frozenset({"success", "failure", "timeout", "recovered"})


class IntegrationHealthError(Exception):
    """Domain validation or state error for integration health tracking."""

    def __init__(self, message, status_code=400, code="integration_health_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _serialize_event(row):
    return {
        "id": row["id"],
        "event_id": row["event_id"],
        "provider_name": row["provider_name"],
        "operation": row["operation"],
        "status": row["status"],
        "latency_ms": row["latency_ms"],
        "error_category": row["error_category"],
        "error_message": row["error_message"],
        "retry_count": row["retry_count"],
        "is_resolved": bool(row["is_resolved"]),
        "resolution_notes": row["resolution_notes"],
        "resolved_at": row["resolved_at"],
        "created_at": row["created_at"],
    }


def record_integration_event(db_path, data):
    """Persist an external/AI integration event idempotently."""
    provider = data.get("provider_name")
    operation = data.get("operation")
    status = str(data.get("status", "")).strip().lower()
    if not isinstance(provider, str) or not provider.strip():
        raise IntegrationHealthError("'provider_name' must be a non-empty string", 400, "invalid_provider")
    if not isinstance(operation, str) or not operation.strip():
        raise IntegrationHealthError("'operation' must be a non-empty string", 400, "invalid_operation")
    if status not in VALID_INTEGRATION_STATUSES:
        raise IntegrationHealthError(
            f"'status' must be one of: {', '.join(sorted(VALID_INTEGRATION_STATUSES))}",
            400,
            "invalid_status",
        )

    latency = data.get("latency_ms", 0.0)
    if isinstance(latency, bool) or not isinstance(latency, (int, float)) or latency < 0:
        raise IntegrationHealthError("'latency_ms' must be a non-negative number", 400, "invalid_latency")

    retry_count = data.get("retry_count", 0)
    if isinstance(retry_count, bool) or not isinstance(retry_count, int) or retry_count < 0:
        raise IntegrationHealthError("'retry_count' must be a non-negative integer", 400, "invalid_retry_count")

    ev_id = data.get("event_id")
    cleaned_ev_id = ev_id.strip() if isinstance(ev_id, str) and ev_id.strip() else None
    is_resolved = 1 if status in ("success", "recovered") else 0
    now_iso = _utc_now_iso()

    with db_transaction(db_path, immediate=True) as conn:
        if cleaned_ev_id:
            existing = conn.execute(
                "SELECT * FROM integration_events WHERE event_id = ?;",
                (cleaned_ev_id,),
            ).fetchone()
            if existing:
                return _serialize_event(existing), False

        cur = conn.execute(
            """
            INSERT INTO integration_events (
                event_id, provider_name, operation, status, latency_ms,
                error_category, error_message, retry_count, is_resolved, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                cleaned_ev_id,
                provider.strip(),
                operation.strip(),
                status,
                float(latency),
                data.get("error_category").strip() if isinstance(data.get("error_category"), str) else None,
                str(data.get("error_message"))[:500] if data.get("error_message") is not None else None,
                retry_count,
                is_resolved,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM integration_events WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return _serialize_event(row), True


def list_integration_events(db_path, *, provider_name=None, status=None, page=1, limit=20):
    """List paginated integration events with optional provider and status filters."""
    clauses = []
    params = []
    if provider_name:
        clauses.append("LOWER(provider_name) = LOWER(?)")
        params.append(provider_name.strip())
    if status:
        st = status.strip().lower()
        if st not in VALID_INTEGRATION_STATUSES:
            raise IntegrationHealthError("Invalid integration 'status'", 400, "invalid_status")
        clauses.append("status = ?")
        params.append(st)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM integration_events {where_sql};", params
        ).fetchone()["cnt"]
        rows = conn.execute(
            f"SELECT * FROM integration_events {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?;",
            [*params, limit, offset],
        ).fetchall()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return {
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "events": [_serialize_event(r) for r in rows],
    }


def resolve_integration_event(db_path, event_row_id, resolution_notes=None):
    """Mark a failed/timeout integration event as resolved."""
    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute("SELECT * FROM integration_events WHERE id = ?;", (event_row_id,)).fetchone()
        if not row:
            raise IntegrationHealthError("Integration event not found", 404, "event_not_found")
        conn.execute(
            """
            UPDATE integration_events
            SET is_resolved = 1,
                resolution_notes = COALESCE(?, resolution_notes),
                resolved_at = COALESCE(resolved_at, ?)
            WHERE id = ?;
            """,
            (
                resolution_notes.strip() if isinstance(resolution_notes, str) and resolution_notes.strip() else None,
                now_iso,
                event_row_id,
            ),
        )
        updated = conn.execute("SELECT * FROM integration_events WHERE id = ?;", (event_row_id,)).fetchone()
        return _serialize_event(updated)


def get_integration_health_summary(db_path, provider_name=None):
    """Compute provider-level success rate, unresolved failures, and average latency."""
    clauses = []
    params = []
    if provider_name:
        clauses.append("LOWER(provider_name) = LOWER(?)")
        params.append(provider_name.strip())
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with db_session(db_path) as conn:
        rows = conn.execute(
            f"SELECT provider_name, status, latency_ms, is_resolved FROM integration_events {where_sql};",
            params,
        ).fetchall()

    total = len(rows)
    if total == 0:
        return {
            "total_events": 0,
            "success_rate_percent": None,
            "unresolved_failures": 0,
            "average_latency_ms": None,
            "providers": {},
        }

    providers = {}
    ok_total = 0
    unresolved_total = 0
    lat_sum = 0.0
    for r in rows:
        p = r["provider_name"]
        b = providers.setdefault(
            p,
            {"total": 0, "success_count": 0, "failure_or_timeout_count": 0, "unresolved_count": 0},
        )
        b["total"] += 1
        lat_sum += float(r["latency_ms"])
        if r["status"] in ("success", "recovered"):
            ok_total += 1
            b["success_count"] += 1
        else:
            b["failure_or_timeout_count"] += 1
            if not r["is_resolved"]:
                unresolved_total += 1
                b["unresolved_count"] += 1

    return {
        "total_events": total,
        "success_rate_percent": round((ok_total / float(total)) * 100.0, 2),
        "unresolved_failures": unresolved_total,
        "average_latency_ms": round(lat_sum / float(total), 3),
        "providers": providers,
    }
