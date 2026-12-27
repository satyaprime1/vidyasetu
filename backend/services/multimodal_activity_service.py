"""Interactive Multimodal Activity Recording service with offline idempotency."""

from datetime import datetime
import json
from database import db_session, db_transaction
from services.multimodal_package_service import MultimodalError

VALID_ACTIVITY_TYPES = frozenset(
    {"interactive_task", "comprehension", "audio_learning", "visual_interpretation", "practice"}
)
VALID_COMPLETION_STATUSES = frozenset({"started", "in_progress", "completed"})


def _serialize_activity(row):
    return {
        "id": row["id"],
        "activity_event_id": row["activity_event_id"],
        "student_id": row["student_id"],
        "lesson_id": row["lesson_id"],
        "package_id": row["package_id"],
        "package_version": row["package_version"],
        "activity_type": row["activity_type"],
        "response": json.loads(row["response_json"]) if row["response_json"] else None,
        "completion_status": row["completion_status"],
        "score_percent": row["score_percent"],
        "client_timestamp": row["client_timestamp"],
        "sync_status": row["sync_status"],
        "created_at": row["created_at"],
    }


def record_multimodal_activity(db_path, student_id, data):
    """Persist an interactive multimodal activity idempotently with timestamp preservation."""
    event_id = data.get("activity_event_id")
    package_id = data.get("package_id")
    activity_type = str(data.get("activity_type", "")).strip().lower()
    completion_status = str(data.get("completion_status", "completed")).strip().lower()
    client_ts = data.get("client_timestamp")

    if not isinstance(event_id, str) or not event_id.strip():
        raise MultimodalError("'activity_event_id' must be a non-empty string", 400, "invalid_event_id")
    if isinstance(package_id, bool) or not isinstance(package_id, int) or package_id <= 0:
        raise MultimodalError("'package_id' must be a positive integer", 400, "invalid_package_id")
    if activity_type not in VALID_ACTIVITY_TYPES:
        raise MultimodalError("Invalid 'activity_type'", 400, "invalid_activity_type")
    if completion_status not in VALID_COMPLETION_STATUSES:
        raise MultimodalError("Invalid 'completion_status'", 400, "invalid_completion_status")
    if not isinstance(client_ts, str) or not client_ts.strip():
        raise MultimodalError("'client_timestamp' must be a valid ISO-8601 timestamp", 400, "invalid_timestamp")
    try:
        datetime.fromisoformat(client_ts.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise MultimodalError("'client_timestamp' must be a valid ISO-8601 timestamp", 400, "invalid_timestamp") from exc

    score = data.get("score_percent")
    if score is not None and (isinstance(score, bool) or not isinstance(score, (int, float)) or score < 0 or score > 100):
        raise MultimodalError("'score_percent' must be between 0 and 100", 400, "invalid_score")

    response_payload = data.get("response")
    response_json = json.dumps(response_payload, ensure_ascii=False) if response_payload is not None else None

    with db_transaction(db_path, immediate=True) as conn:
        existing = conn.execute(
            "SELECT * FROM multimodal_activities WHERE activity_event_id = ?;",
            (event_id.strip(),),
        ).fetchone()
        if existing:
            if existing["student_id"] != student_id:
                raise MultimodalError("Forbidden: activity_event_id belongs to another student", 403, "forbidden")
            return _serialize_activity(existing), False

        pkg = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not pkg:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")
        if pkg["student_id"] is not None and pkg["student_id"] != student_id:
            raise MultimodalError("Forbidden: package belongs to another student", 403, "forbidden")

        pkg_ver = data.get("package_version", pkg["version"])
        if isinstance(pkg_ver, bool) or not isinstance(pkg_ver, int) or pkg_ver < 1:
            raise MultimodalError("'package_version' must be a positive integer", 400, "invalid_version")

        cur = conn.execute(
            """
            INSERT INTO multimodal_activities (
                activity_event_id, student_id, lesson_id, package_id, package_version,
                activity_type, response_json, completion_status, score_percent,
                client_timestamp, sync_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'synced');
            """,
            (
                event_id.strip(),
                student_id,
                pkg["lesson_id"],
                package_id,
                pkg_ver,
                activity_type,
                response_json,
                completion_status,
                float(score) if score is not None else None,
                client_ts.strip(),
            ),
        )
        row = conn.execute("SELECT * FROM multimodal_activities WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return _serialize_activity(row), True


def list_student_multimodal_activities(
    db_path,
    student_id,
    *,
    lesson_id=None,
    package_id=None,
    page=1,
    limit=20,
):
    clauses = ["student_id = ?"]
    params = [student_id]
    if lesson_id is not None:
        clauses.append("lesson_id = ?")
        params.append(lesson_id)
    if package_id is not None:
        clauses.append("package_id = ?")
        params.append(package_id)

    where_sql = f"WHERE {' AND '.join(clauses)}"
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM multimodal_activities {where_sql};",
            params,
        ).fetchone()["cnt"]
        rows = conn.execute(
            f"""
            SELECT * FROM multimodal_activities {where_sql}
            ORDER BY client_timestamp DESC, id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, limit, offset],
        ).fetchall()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return {
        "student_id": student_id,
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "activities": [_serialize_activity(r) for r in rows],
    }
