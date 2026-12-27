"""Unified Notification and Event Management service for VidyaSetu."""

from datetime import datetime, timezone
import re
from database import db_session, db_transaction

VALID_NOTIFICATION_TYPES = frozenset(
    {
        "revision_due",
        "assessment_published",
        "review_resolved",
        "sync_conflict",
        "study_plan_reminder",
        "system",
    }
)
VALID_PRIORITIES = frozenset({"low", "normal", "high"})
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_PREF_BY_TYPE = {
    "revision_due": "revision_reminders_enabled",
    "assessment_published": "assessment_alerts_enabled",
    "review_resolved": "assessment_alerts_enabled",
    "sync_conflict": "sync_alerts_enabled",
    "study_plan_reminder": "study_plan_alerts_enabled",
}


class NotificationError(Exception):
    """Domain validation, ownership, or state error for notifications."""

    def __init__(self, message, status_code=400, code="notification_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _serialize_notification(row):
    return {
        "id": row["id"],
        "student_id": row["student_id"],
        "notification_type": row["notification_type"],
        "title": row["title"],
        "message": row["message"],
        "priority": row["priority"],
        "source_table": row["source_table"],
        "source_id": row["source_id"],
        "dedup_key": row["dedup_key"],
        "is_read": bool(row["is_read"]),
        "read_at": row["read_at"],
        "created_at": row["created_at"],
    }


def _default_preferences(student_id):
    return {
        "student_id": student_id,
        "revision_reminders_enabled": True,
        "assessment_alerts_enabled": True,
        "sync_alerts_enabled": True,
        "study_plan_alerts_enabled": True,
        "quiet_hours_start": None,
        "quiet_hours_end": None,
        "updated_at": None,
    }


def _serialize_preferences(row):
    return {
        "student_id": row["student_id"],
        "revision_reminders_enabled": bool(row["revision_reminders_enabled"]),
        "assessment_alerts_enabled": bool(row["assessment_alerts_enabled"]),
        "sync_alerts_enabled": bool(row["sync_alerts_enabled"]),
        "study_plan_alerts_enabled": bool(row["study_plan_alerts_enabled"]),
        "quiet_hours_start": row["quiet_hours_start"],
        "quiet_hours_end": row["quiet_hours_end"],
        "updated_at": row["updated_at"],
    }


def get_notification_preferences(db_path, student_id):
    """Retrieve a student's notification preferences (or defaults if unset)."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM notification_preferences WHERE student_id = ?;",
            (student_id,),
        ).fetchone()
    return _serialize_preferences(row) if row else _default_preferences(student_id)


def update_notification_preferences(db_path, student_id, data):
    """Validate and update a student's notification preferences."""
    if not isinstance(data, dict) or not data:
        raise NotificationError("Request body must be a non-empty JSON object", 400, "invalid_payload")

    bool_fields = (
        "revision_reminders_enabled",
        "assessment_alerts_enabled",
        "sync_alerts_enabled",
        "study_plan_alerts_enabled",
    )
    current = get_notification_preferences(db_path, student_id)
    for field in bool_fields:
        if field in data:
            if not isinstance(data[field], bool):
                raise NotificationError(f"'{field}' must be a boolean", 400, "invalid_preference")
            current[field] = data[field]

    for q_field in ("quiet_hours_start", "quiet_hours_end"):
        if q_field in data:
            val = data[q_field]
            if val is not None and (not isinstance(val, str) or not TIME_RE.match(val.strip())):
                raise NotificationError(
                    f"'{q_field}' must be a valid HH:MM 24-hour time or null",
                    400,
                    "invalid_quiet_hours",
                )
            current[q_field] = val.strip() if isinstance(val, str) else None

    if (current["quiet_hours_start"] is None) != (current["quiet_hours_end"] is None):
        raise NotificationError(
            "Both 'quiet_hours_start' and 'quiet_hours_end' must be set together",
            400,
            "invalid_quiet_hours",
        )

    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        conn.execute(
            """
            INSERT INTO notification_preferences (
                student_id, revision_reminders_enabled, assessment_alerts_enabled,
                sync_alerts_enabled, study_plan_alerts_enabled,
                quiet_hours_start, quiet_hours_end, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id) DO UPDATE SET
                revision_reminders_enabled = excluded.revision_reminders_enabled,
                assessment_alerts_enabled = excluded.assessment_alerts_enabled,
                sync_alerts_enabled = excluded.sync_alerts_enabled,
                study_plan_alerts_enabled = excluded.study_plan_alerts_enabled,
                quiet_hours_start = excluded.quiet_hours_start,
                quiet_hours_end = excluded.quiet_hours_end,
                updated_at = excluded.updated_at;
            """,
            (
                student_id,
                1 if current["revision_reminders_enabled"] else 0,
                1 if current["assessment_alerts_enabled"] else 0,
                1 if current["sync_alerts_enabled"] else 0,
                1 if current["study_plan_alerts_enabled"] else 0,
                current["quiet_hours_start"],
                current["quiet_hours_end"],
                now_iso,
            ),
        )
        row = conn.execute(
            "SELECT * FROM notification_preferences WHERE student_id = ?;",
            (student_id,),
        ).fetchone()
    return _serialize_preferences(row)


def _insert_notification_tx(
    conn,
    student_id,
    *,
    notification_type,
    title,
    message,
    priority="normal",
    source_table=None,
    source_id=None,
    dedup_key=None,
):
    if notification_type not in VALID_NOTIFICATION_TYPES:
        raise NotificationError("Invalid 'notification_type'", 400, "invalid_notification_type")
    if priority not in VALID_PRIORITIES:
        raise NotificationError("Invalid 'priority'", 400, "invalid_priority")
    if not isinstance(title, str) or not title.strip():
        raise NotificationError("'title' must be a non-empty string", 400, "invalid_title")
    if not isinstance(message, str) or not message.strip():
        raise NotificationError("'message' must be a non-empty string", 400, "invalid_message")

    pref_row = conn.execute(
        "SELECT * FROM notification_preferences WHERE student_id = ?;",
        (student_id,),
    ).fetchone()
    pref_col = _PREF_BY_TYPE.get(notification_type)
    if pref_row and pref_col and not bool(pref_row[pref_col]):
        return None, False, True

    cleaned_dedup = dedup_key.strip() if isinstance(dedup_key, str) and dedup_key.strip() else None
    if cleaned_dedup:
        existing = conn.execute(
            "SELECT * FROM notifications WHERE student_id = ? AND dedup_key = ?;",
            (student_id, cleaned_dedup),
        ).fetchone()
        if existing:
            return _serialize_notification(existing), False, False

    now_iso = _utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO notifications (
            student_id, notification_type, title, message, priority,
            source_table, source_id, dedup_key, is_read, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?);
        """,
        (
            student_id,
            notification_type,
            title.strip(),
            message.strip(),
            priority,
            source_table,
            source_id,
            cleaned_dedup,
            now_iso,
        ),
    )
    created = conn.execute("SELECT * FROM notifications WHERE id = ?;", (cur.lastrowid,)).fetchone()
    return _serialize_notification(created), True, False


def create_notification(
    db_path,
    student_id,
    *,
    notification_type,
    title,
    message,
    priority="normal",
    source_table=None,
    source_id=None,
    dedup_key=None,
):
    """Create a notification idempotently, respecting student preferences."""
    with db_transaction(db_path, immediate=True) as conn:
        notif, created, suppressed = _insert_notification_tx(
            conn,
            student_id,
            notification_type=notification_type,
            title=title,
            message=message,
            priority=priority,
            source_table=source_table,
            source_id=source_id,
            dedup_key=dedup_key,
        )
    return {"notification": notif, "created": created, "suppressed": suppressed}


def sync_student_notifications_from_events(db_path, student_id, *, reference_date=None):
    """Generate deduplicated notifications from revisions, assessments, reviews, and sync conflicts."""
    if reference_date is not None:
        if not isinstance(reference_date, str) or not DATE_RE.match(reference_date.strip()):
            raise NotificationError("'reference_date' must be a valid YYYY-MM-DD date", 400, "invalid_date")
        ref_iso = reference_date.strip()
    else:
        ref_iso = datetime.now(timezone.utc).date().isoformat()

    created_count = 0
    replayed_count = 0
    suppressed_count = 0

    with db_transaction(db_path, immediate=True) as conn:
        due_revs = conn.execute(
            """
            SELECT id, topic, scheduled_date
            FROM revision_schedule
            WHERE student_id = ? AND status = 'scheduled' AND scheduled_date <= ?
            ORDER BY scheduled_date ASC, id ASC LIMIT 50;
            """,
            (student_id, ref_iso),
        ).fetchall()
        for rev in due_revs:
            is_overdue = rev["scheduled_date"] < ref_iso
            _, c, s = _insert_notification_tx(
                conn,
                student_id,
                notification_type="revision_due",
                title=f"{'Overdue' if is_overdue else 'Due'} revision: {rev['topic']}",
                message=f"Revision for '{rev['topic']}' was scheduled for {rev['scheduled_date']}.",
                priority="high" if is_overdue else "normal",
                source_table="revision_schedule",
                source_id=rev["id"],
                dedup_key=f"revision_due:{rev['id']}:{rev['scheduled_date']}",
            )
            created_count += int(c)
            suppressed_count += int(s)
            replayed_count += int(not c and not s)

        pub_attempts = conn.execute(
            """
            SELECT aa.id, a.title, aa.awarded_marks, aa.max_marks
            FROM assessment_attempts aa
            JOIN assessments a ON a.id = aa.assessment_id
            WHERE aa.student_id = ? AND aa.status = 'published'
            ORDER BY aa.id DESC LIMIT 50;
            """,
            (student_id,),
        ).fetchall()
        for att in pub_attempts:
            _, c, s = _insert_notification_tx(
                conn,
                student_id,
                notification_type="assessment_published",
                title=f"Result published: {att['title']}",
                message=f"Your score ({att['awarded_marks']}/{att['max_marks']}) is now available.",
                priority="normal",
                source_table="assessment_attempts",
                source_id=att["id"],
                dedup_key=f"assessment_published:{att['id']}",
            )
            created_count += int(c)
            suppressed_count += int(s)
            replayed_count += int(not c and not s)

        resolved_reviews = conn.execute(
            """
            SELECT id, status, revised_marks
            FROM assessment_reviews
            WHERE student_id = ? AND status IN ('approved', 'rejected')
            ORDER BY id DESC LIMIT 50;
            """,
            (student_id,),
        ).fetchall()
        for rv in resolved_reviews:
            _, c, s = _insert_notification_tx(
                conn,
                student_id,
                notification_type="review_resolved",
                title=f"Review {rv['status']}",
                message=f"Your answer review request #{rv['id']} was {rv['status']}.",
                priority="normal",
                source_table="assessment_reviews",
                source_id=rv["id"],
                dedup_key=f"review_resolved:{rv['id']}:{rv['status']}",
            )
            created_count += int(c)
            suppressed_count += int(s)
            replayed_count += int(not c and not s)

        conflicts = conn.execute(
            """
            SELECT id, event_id, entity_type
            FROM activity_events
            WHERE student_id = ? AND sync_status = 'conflict'
            ORDER BY id DESC LIMIT 50;
            """,
            (student_id,),
        ).fetchall()
        for cf in conflicts:
            _, c, s = _insert_notification_tx(
                conn,
                student_id,
                notification_type="sync_conflict",
                title="Offline sync conflict detected",
                message=f"Sync event '{cf['event_id']}' ({cf['entity_type']}) requires conflict resolution.",
                priority="high",
                source_table="activity_events",
                source_id=cf["id"],
                dedup_key=f"sync_conflict:{cf['event_id']}",
            )
            created_count += int(c)
            suppressed_count += int(s)
            replayed_count += int(not c and not s)

    return {
        "student_id": student_id,
        "reference_date": ref_iso,
        "created_count": created_count,
        "deduplicated_count": replayed_count,
        "suppressed_count": suppressed_count,
    }


def list_student_notifications(
    db_path,
    student_id,
    *,
    unread_only=False,
    notification_type=None,
    page=1,
    limit=20,
):
    """List paginated student notifications and unread count."""
    clauses = ["student_id = ?"]
    params = [student_id]
    if unread_only:
        clauses.append("is_read = 0")
    if notification_type:
        nt = notification_type.strip().lower()
        if nt not in VALID_NOTIFICATION_TYPES:
            raise NotificationError("Invalid 'notification_type'", 400, "invalid_notification_type")
        clauses.append("notification_type = ?")
        params.append(nt)

    where_sql = " AND ".join(clauses)
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(f"SELECT COUNT(*) AS cnt FROM notifications WHERE {where_sql};", params).fetchone()["cnt"]
        unread_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM notifications WHERE student_id = ? AND is_read = 0;",
            (student_id,),
        ).fetchone()["cnt"]
        rows = conn.execute(
            f"""
            SELECT * FROM notifications
            WHERE {where_sql}
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, limit, offset],
        ).fetchall()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return {
        "student_id": student_id,
        "unread_count": int(unread_count),
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "notifications": [_serialize_notification(r) for r in rows],
    }


def mark_notification_read(db_path, notification_id, student_id, is_admin=False):
    """Mark a single notification as read (preserving existing read_at if already read)."""
    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute("SELECT * FROM notifications WHERE id = ?;", (notification_id,)).fetchone()
        if not row:
            raise NotificationError("Notification not found", 404, "notification_not_found")
        if not is_admin and row["student_id"] != student_id:
            raise NotificationError("Forbidden: cannot modify another student's notification", 403, "forbidden")
        if not row["is_read"]:
            conn.execute(
                "UPDATE notifications SET is_read = 1, read_at = ? WHERE id = ?;",
                (now_iso, notification_id),
            )
            row = conn.execute("SELECT * FROM notifications WHERE id = ?;", (notification_id,)).fetchone()
    return _serialize_notification(row)


def mark_all_notifications_read(db_path, student_id):
    """Mark all unread notifications for a student as read."""
    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        cur = conn.execute(
            "UPDATE notifications SET is_read = 1, read_at = ? WHERE student_id = ? AND is_read = 0;",
            (now_iso, student_id),
        )
        updated_count = cur.rowcount
    return {"student_id": student_id, "marked_read_count": int(updated_count)}
