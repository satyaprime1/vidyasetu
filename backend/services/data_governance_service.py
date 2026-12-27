"""Learning Data Governance, Retention Policy & Access Auditing service."""

from datetime import datetime, timedelta, timezone
import json
from database import db_session, db_transaction


class DataGovernanceError(Exception):
    """Domain validation error for data governance."""

    def __init__(self, message, status_code=400, code="governance_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_policy():
    return {
        "activity_events_retention_days": 365,
        "notifications_retention_days": 180,
        "background_jobs_retention_days": 90,
        "preserve_completed_assessments": True,
        "updated_by": None,
        "updated_at": None,
    }


def get_retention_policy(db_path):
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM data_retention_policies WHERE id = 1;").fetchone()
    if not row:
        return _default_policy()
    return {
        "activity_events_retention_days": row["activity_events_retention_days"],
        "notifications_retention_days": row["notifications_retention_days"],
        "background_jobs_retention_days": row["background_jobs_retention_days"],
        "preserve_completed_assessments": bool(row["preserve_completed_assessments"]),
        "updated_by": row["updated_by"],
        "updated_at": row["updated_at"],
    }


def update_retention_policy(db_path, data, updated_by="admin"):
    if not isinstance(data, dict) or not data:
        raise DataGovernanceError("Request body must be a non-empty JSON object", 400, "invalid_payload")
    current = get_retention_policy(db_path)
    bounds = {
        "activity_events_retention_days": (30, 3650),
        "notifications_retention_days": (7, 1825),
        "background_jobs_retention_days": (7, 1825),
    }
    for field, (min_v, max_v) in bounds.items():
        if field in data:
            val = data[field]
            if isinstance(val, bool) or not isinstance(val, int) or val < min_v or val > max_v:
                raise DataGovernanceError(
                    f"'{field}' must be an integer between {min_v} and {max_v}", 400, "invalid_retention_days"
                )
            current[field] = val

    if "preserve_completed_assessments" in data:
        if not isinstance(data["preserve_completed_assessments"], bool):
            raise DataGovernanceError("'preserve_completed_assessments' must be a boolean", 400, "invalid_flag")
        current["preserve_completed_assessments"] = data["preserve_completed_assessments"]

    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        conn.execute(
            """
            INSERT INTO data_retention_policies (
                id, activity_events_retention_days, notifications_retention_days,
                background_jobs_retention_days, preserve_completed_assessments, updated_by, updated_at
            )
            VALUES (1, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                activity_events_retention_days = excluded.activity_events_retention_days,
                notifications_retention_days = excluded.notifications_retention_days,
                background_jobs_retention_days = excluded.background_jobs_retention_days,
                preserve_completed_assessments = excluded.preserve_completed_assessments,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at;
            """,
            (
                current["activity_events_retention_days"],
                current["notifications_retention_days"],
                current["background_jobs_retention_days"],
                1 if current["preserve_completed_assessments"] else 0,
                updated_by,
                now_iso,
            ),
        )
        conn.execute(
            """
            INSERT INTO data_governance_audit (actor_id, student_id, action, resource_type, details_json, created_at)
            VALUES (?, NULL, 'update_retention_policy', 'data_retention_policies', ?, ?);
            """,
            (updated_by, json.dumps(current), now_iso),
        )
    return get_retention_policy(db_path)


def preview_student_data_governance(db_path, student_id, actor_id="system", reference_date=None):
    """Non-destructive dry-run preview of records eligible for archival under current policy."""
    policy = get_retention_policy(db_path)
    now_dt = (
        datetime.fromisoformat(reference_date + "T00:00:00+00:00")
        if reference_date
        else datetime.now(timezone.utc)
    )
    act_cutoff = (now_dt - timedelta(days=policy["activity_events_retention_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    notif_cutoff = (now_dt - timedelta(days=policy["notifications_retention_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    job_cutoff = (now_dt - timedelta(days=policy["background_jobs_retention_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")

    with db_transaction(db_path, immediate=True) as conn:
        act_eligible = conn.execute(
            """
            SELECT COUNT(*) AS cnt FROM activity_events
            WHERE student_id = ? AND sync_status = 'synced' AND client_timestamp < ?;
            """,
            (student_id, act_cutoff),
        ).fetchone()["cnt"]
        notif_eligible = conn.execute(
            """
            SELECT COUNT(*) AS cnt FROM notifications
            WHERE student_id = ? AND is_read = 1 AND created_at < ?;
            """,
            (student_id, notif_cutoff),
        ).fetchone()["cnt"]
        job_eligible = conn.execute(
            """
            SELECT COUNT(*) AS cnt FROM background_jobs
            WHERE student_id = ? AND status IN ('completed', 'cancelled') AND created_at < ?;
            """,
            (student_id, job_cutoff),
        ).fetchone()["cnt"]

        conn.execute(
            """
            INSERT INTO data_governance_audit (actor_id, student_id, action, resource_type, details_json, created_at)
            VALUES (?, ?, 'governance_dry_run_preview', 'student_records', ?, ?);
            """,
            (
                actor_id,
                student_id,
                json.dumps(
                    {
                        "activity_events_eligible": int(act_eligible),
                        "notifications_eligible": int(notif_eligible),
                        "background_jobs_eligible": int(job_eligible),
                    }
                ),
                _utc_now_iso(),
            ),
        )

    return {
        "student_id": student_id,
        "dry_run": True,
        "policy": policy,
        "eligible_for_archival": {
            "synced_activity_events": int(act_eligible),
            "read_notifications": int(notif_eligible),
            "completed_background_jobs": int(job_eligible),
        },
        "preserved_categories": (
            ["assessment_attempts", "quiz_attempts", "learning_progress"]
            if policy["preserve_completed_assessments"]
            else ["learning_progress"]
        ),
    }


def list_data_governance_audit(db_path, *, student_id=None, page=1, limit=20):
    clauses = []
    params = []
    if student_id:
        clauses.append("student_id = ?")
        params.append(student_id.strip())
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM data_governance_audit {where_sql};", params
        ).fetchone()["cnt"]
        rows = conn.execute(
            f"SELECT * FROM data_governance_audit {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?;",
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
        "audit_records": [
            {
                "id": r["id"],
                "actor_id": r["actor_id"],
                "student_id": r["student_id"],
                "action": r["action"],
                "resource_type": r["resource_type"],
                "details": json.loads(r["details_json"]) if r["details_json"] else None,
                "created_at": r["created_at"],
            }
            for r in rows
        ],
    }
