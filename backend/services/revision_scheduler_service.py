"""Configurable, deterministic revision scheduling engine for VidyaSetu."""

from datetime import date, datetime, timedelta, timezone
import re
from database import db_session, db_transaction

DEFAULT_REVISION_INTERVALS = (1, 3, 7, 14)
VALID_REVISION_STATUSES = frozenset({"scheduled", "completed", "skipped", "missed", "cancelled"})
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_SCHEDULING_WINDOW_DAYS = 180


class RevisionSchedulerError(Exception):
    """Domain validation, ownership, or conflict error for revision scheduling."""

    def __init__(self, message, status_code=400, code="revision_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_date(value, field_name):
    if not isinstance(value, str) or not DATE_RE.match(value.strip()):
        raise RevisionSchedulerError(
            f"'{field_name}' must be a valid YYYY-MM-DD date", 400, "invalid_date"
        )
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise RevisionSchedulerError(
            f"'{field_name}' is not a valid calendar date", 400, "invalid_date"
        ) from exc


def _normalize_intervals(intervals_days):
    if intervals_days is None:
        return DEFAULT_REVISION_INTERVALS
    if not isinstance(intervals_days, (list, tuple)) or not intervals_days:
        raise RevisionSchedulerError(
            "'intervals_days' must be a non-empty list of positive integers", 400, "invalid_intervals"
        )
    cleaned = []
    for item in intervals_days:
        if isinstance(item, bool) or not isinstance(item, int) or item < 1 or item > MAX_SCHEDULING_WINDOW_DAYS:
            raise RevisionSchedulerError(
                f"Each interval must be an integer between 1 and {MAX_SCHEDULING_WINDOW_DAYS}",
                400,
                "invalid_intervals",
            )
        cleaned.append(item)
    return tuple(cleaned)


def _normalize_topic_key(topic, lesson_id=None):
    base = re.sub(r"\s+", " ", topic.strip().lower())
    return f"lesson:{lesson_id}" if lesson_id is not None else f"topic:{base}"


def _serialize_revision(row, reference_date=None):
    ref_iso = reference_date or datetime.now(timezone.utc).date().isoformat()
    effective_status = row["status"]
    is_overdue = effective_status == "scheduled" and row["scheduled_date"] < ref_iso
    return {
        "id": row["id"],
        "student_id": row["student_id"],
        "lesson_id": row["lesson_id"],
        "plan_id": row["plan_id"],
        "topic": row["topic"],
        "subject": row["subject"],
        "scheduled_date": row["scheduled_date"],
        "interval_step": row["interval_step"],
        "interval_days": row["interval_days"],
        "status": row["status"],
        "is_overdue": is_overdue,
        "notes": row["notes"],
        "sync_event_id": row["sync_event_id"],
        "completed_at": row["completed_at"],
        "actual_duration_minutes": row["actual_duration_minutes"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def schedule_revision(
    db_path,
    student_id,
    *,
    topic=None,
    lesson_id=None,
    plan_id=None,
    subject=None,
    scheduled_date=None,
    interval_step=1,
    intervals_days=None,
    sync_event_id=None,
    notes=None,
    reference_date=None,
):
    """Schedule a revision task, enforcing idempotency and active-topic uniqueness."""
    intervals = _normalize_intervals(intervals_days)
    if isinstance(interval_step, bool) or not isinstance(interval_step, int) or interval_step < 1:
        raise RevisionSchedulerError("'interval_step' must be a positive integer", 400, "invalid_interval_step")

    ref_d = _parse_date(reference_date, "reference_date") if reference_date else datetime.now(timezone.utc).date()
    step_idx = min(interval_step - 1, len(intervals) - 1)
    interval_days = intervals[step_idx]

    if scheduled_date is not None:
        sched_d = _parse_date(scheduled_date, "scheduled_date")
    else:
        sched_d = ref_d + timedelta(days=interval_days)

    if (sched_d - ref_d).days > MAX_SCHEDULING_WINDOW_DAYS:
        raise RevisionSchedulerError(
            f"'scheduled_date' cannot be more than {MAX_SCHEDULING_WINDOW_DAYS} days ahead",
            400,
            "exceeds_max_window",
        )

    cleaned_sync = None
    if sync_event_id is not None:
        if not isinstance(sync_event_id, str) or not sync_event_id.strip():
            raise RevisionSchedulerError("'sync_event_id' must be a non-empty string", 400, "invalid_sync_event_id")
        cleaned_sync = sync_event_id.strip()

    with db_transaction(db_path, immediate=True) as conn:
        if cleaned_sync:
            existing_sync = conn.execute(
                "SELECT * FROM revision_schedule WHERE sync_event_id = ?;",
                (cleaned_sync,),
            ).fetchone()
            if existing_sync:
                if existing_sync["student_id"] != student_id:
                    raise RevisionSchedulerError(
                        "Forbidden: sync_event_id belongs to another student", 403, "forbidden"
                    )
                return _serialize_revision(existing_sync, ref_d.isoformat()), False

        resolved_topic = topic.strip() if isinstance(topic, str) and topic.strip() else None
        resolved_subject = subject.strip() if isinstance(subject, str) and subject.strip() else None

        if lesson_id is not None:
            if isinstance(lesson_id, bool) or not isinstance(lesson_id, int) or lesson_id <= 0:
                raise RevisionSchedulerError("'lesson_id' must be a positive integer", 400, "invalid_lesson_id")
            lesson_row = conn.execute(
                "SELECT id, title, subject FROM lessons WHERE id = ?;",
                (lesson_id,),
            ).fetchone()
            if not lesson_row:
                raise RevisionSchedulerError("Referenced lesson not found", 404, "lesson_not_found")
            if not resolved_topic:
                resolved_topic = lesson_row["title"]
            if not resolved_subject:
                resolved_subject = lesson_row["subject"]

        if not resolved_topic:
            raise RevisionSchedulerError("'topic' or 'lesson_id' is required", 400, "missing_topic")

        if plan_id is not None:
            plan_row = conn.execute(
                "SELECT id, student_id FROM study_plans WHERE id = ?;",
                (plan_id,),
            ).fetchone()
            if not plan_row:
                raise RevisionSchedulerError("Referenced study plan not found", 404, "plan_not_found")
            if plan_row["student_id"] != student_id:
                raise RevisionSchedulerError("Forbidden: study plan belongs to another student", 403, "forbidden")

        topic_key = _normalize_topic_key(resolved_topic, lesson_id=lesson_id)
        duplicate_active = conn.execute(
            """
            SELECT id FROM revision_schedule
            WHERE student_id = ? AND topic_key = ? AND status = 'scheduled';
            """,
            (student_id, topic_key),
        ).fetchone()
        if duplicate_active:
            raise RevisionSchedulerError(
                f"An active revision is already scheduled for '{resolved_topic}'",
                409,
                "duplicate_active_revision",
            )

        now_iso = _utc_now_iso()
        cur = conn.execute(
            """
            INSERT INTO revision_schedule (
                student_id, lesson_id, plan_id, topic, topic_key, subject,
                scheduled_date, interval_step, interval_days, status,
                notes, sync_event_id, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?, ?, ?);
            """,
            (
                student_id,
                lesson_id,
                plan_id,
                resolved_topic,
                topic_key,
                resolved_subject,
                sched_d.isoformat(),
                interval_step,
                interval_days,
                notes.strip() if isinstance(notes, str) and notes.strip() else None,
                cleaned_sync,
                now_iso,
                now_iso,
            ),
        )
        created = conn.execute(
            "SELECT * FROM revision_schedule WHERE id = ?;",
            (cur.lastrowid,),
        ).fetchone()
        return _serialize_revision(created, ref_d.isoformat()), True


def get_revision_schedule(
    db_path,
    student_id,
    *,
    bucket="all",
    reference_date=None,
    page=1,
    limit=20,
):
    """Retrieve upcoming, overdue, or historical revision tasks with pagination."""
    ref_d = _parse_date(reference_date, "reference_date") if reference_date else datetime.now(timezone.utc).date()
    ref_iso = ref_d.isoformat()

    valid_buckets = ("all", "upcoming", "overdue", "completed", "skipped", "missed")
    if bucket not in valid_buckets:
        raise RevisionSchedulerError(
            f"Invalid 'bucket'. Supported: {', '.join(valid_buckets)}", 400, "invalid_bucket"
        )

    clauses = ["student_id = ?"]
    params = [student_id]
    if bucket == "upcoming":
        clauses.append("status = 'scheduled' AND scheduled_date >= ?")
        params.append(ref_iso)
    elif bucket == "overdue":
        clauses.append("status = 'scheduled' AND scheduled_date < ?")
        params.append(ref_iso)
    elif bucket in ("completed", "skipped", "missed"):
        clauses.append("status = ?")
        params.append(bucket)

    where_sql = " AND ".join(clauses)
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM revision_schedule WHERE {where_sql};",
            params,
        ).fetchone()["cnt"]
        rows = conn.execute(
            f"""
            SELECT * FROM revision_schedule
            WHERE {where_sql}
            ORDER BY scheduled_date ASC, id ASC
            LIMIT ? OFFSET ?;
            """,
            [*params, limit, offset],
        ).fetchall()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return {
        "student_id": student_id,
        "reference_date": ref_iso,
        "bucket": bucket,
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "revisions": [_serialize_revision(r, ref_iso) for r in rows],
    }


def _get_owned_revision(conn, revision_id, student_id, is_admin=False):
    row = conn.execute("SELECT * FROM revision_schedule WHERE id = ?;", (revision_id,)).fetchone()
    if not row:
        raise RevisionSchedulerError("Revision task not found", 404, "revision_not_found")
    if not is_admin and row["student_id"] != student_id:
        raise RevisionSchedulerError(
            "Forbidden: cannot modify another student's revision task", 403, "forbidden"
        )
    return row


def complete_revision(
    db_path,
    revision_id,
    student_id,
    *,
    is_admin=False,
    actual_duration_minutes=None,
    auto_schedule_next=True,
    intervals_days=None,
    reference_date=None,
):
    """Mark a revision task completed and optionally schedule the next interval."""
    intervals = _normalize_intervals(intervals_days)
    if actual_duration_minutes is not None:
        if (
            isinstance(actual_duration_minutes, bool)
            or not isinstance(actual_duration_minutes, int)
            or actual_duration_minutes < 1
            or actual_duration_minutes > 600
        ):
            raise RevisionSchedulerError(
                "'actual_duration_minutes' must be an integer between 1 and 600",
                400,
                "invalid_duration",
            )

    ref_d = _parse_date(reference_date, "reference_date") if reference_date else datetime.now(timezone.utc).date()
    now_iso = _utc_now_iso()

    with db_transaction(db_path, immediate=True) as conn:
        row = _get_owned_revision(conn, revision_id, student_id, is_admin=is_admin)
        if row["status"] == "completed":
            return {
                "revision": _serialize_revision(row, ref_d.isoformat()),
                "next_revision": None,
                "already_completed": True,
            }
        if row["status"] in ("cancelled",):
            raise RevisionSchedulerError(
                "Cannot complete a cancelled revision task", 409, "invalid_transition"
            )

        conn.execute(
            """
            UPDATE revision_schedule
            SET status = 'completed',
                completed_at = ?,
                actual_duration_minutes = COALESCE(?, actual_duration_minutes),
                updated_at = ?
            WHERE id = ?;
            """,
            (now_iso, actual_duration_minutes, now_iso, revision_id),
        )
        updated = conn.execute("SELECT * FROM revision_schedule WHERE id = ?;", (revision_id,)).fetchone()

        next_rev = None
        if auto_schedule_next and row["interval_step"] < len(intervals):
            next_step = row["interval_step"] + 1
            next_days = intervals[next_step - 1]
            next_date = (ref_d + timedelta(days=next_days)).isoformat()
            cur = conn.execute(
                """
                INSERT INTO revision_schedule (
                    student_id, lesson_id, plan_id, topic, topic_key, subject,
                    scheduled_date, interval_step, interval_days, status,
                    notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?, ?);
                """,
                (
                    row["student_id"],
                    row["lesson_id"],
                    row["plan_id"],
                    row["topic"],
                    row["topic_key"],
                    row["subject"],
                    next_date,
                    next_step,
                    next_days,
                    row["notes"],
                    now_iso,
                    now_iso,
                ),
            )
            next_row = conn.execute("SELECT * FROM revision_schedule WHERE id = ?;", (cur.lastrowid,)).fetchone()
            next_rev = _serialize_revision(next_row, ref_d.isoformat())

        return {
            "revision": _serialize_revision(updated, ref_d.isoformat()),
            "next_revision": next_rev,
            "already_completed": False,
        }


def reschedule_revision(
    db_path,
    revision_id,
    student_id,
    *,
    new_date,
    is_admin=False,
    reference_date=None,
):
    """Safely reschedule an active revision without overwriting completed history."""
    target_d = _parse_date(new_date, "scheduled_date")
    ref_d = _parse_date(reference_date, "reference_date") if reference_date else datetime.now(timezone.utc).date()
    if (target_d - ref_d).days > MAX_SCHEDULING_WINDOW_DAYS:
        raise RevisionSchedulerError(
            f"'scheduled_date' cannot exceed {MAX_SCHEDULING_WINDOW_DAYS} days ahead",
            400,
            "exceeds_max_window",
        )

    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = _get_owned_revision(conn, revision_id, student_id, is_admin=is_admin)
        if row["status"] == "completed":
            raise RevisionSchedulerError(
                "Conflict: cannot reschedule an already completed revision task",
                409,
                "completed_revision_conflict",
            )
        if row["status"] == "cancelled":
            raise RevisionSchedulerError(
                "Conflict: cannot reschedule a cancelled revision task",
                409,
                "cancelled_revision_conflict",
            )
        conn.execute(
            """
            UPDATE revision_schedule
            SET scheduled_date = ?, status = 'scheduled', updated_at = ?
            WHERE id = ?;
            """,
            (target_d.isoformat(), now_iso, revision_id),
        )
        updated = conn.execute("SELECT * FROM revision_schedule WHERE id = ?;", (revision_id,)).fetchone()
        return _serialize_revision(updated, ref_d.isoformat())


def update_revision_status(db_path, revision_id, student_id, *, status, is_admin=False, reference_date=None):
    """Transition a revision task to skipped, missed, or cancelled."""
    allowed = ("skipped", "missed", "cancelled")
    if status not in allowed:
        raise RevisionSchedulerError(
            f"Invalid status '{status}'. Use one of: {', '.join(allowed)}",
            400,
            "invalid_status",
        )
    ref_iso = reference_date or datetime.now(timezone.utc).date().isoformat()
    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = _get_owned_revision(conn, revision_id, student_id, is_admin=is_admin)
        if row["status"] == "completed":
            raise RevisionSchedulerError(
                "Conflict: cannot overwrite a completed revision task",
                409,
                "completed_revision_conflict",
            )
        conn.execute(
            "UPDATE revision_schedule SET status = ?, updated_at = ? WHERE id = ?;",
            (status, now_iso, revision_id),
        )
        updated = conn.execute("SELECT * FROM revision_schedule WHERE id = ?;", (revision_id,)).fetchone()
        return _serialize_revision(updated, ref_iso)


def get_revision_history_and_frequency(db_path, student_id, *, subject=None):
    """Return completed/skipped/missed revision history and per-topic frequency."""
    clauses = ["student_id = ?"]
    params = [student_id]
    if subject:
        clauses.append("LOWER(COALESCE(subject, '')) = LOWER(?)")
        params.append(subject.strip())

    with db_session(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM revision_schedule
            WHERE {' AND '.join(clauses)}
            ORDER BY updated_at DESC, id DESC;
            """,
            params,
        ).fetchall()

    freq = {}
    history = []
    for row in rows:
        item = _serialize_revision(row)
        history.append(item)
        t = row["topic"]
        bucket = freq.setdefault(
            t,
            {
                "topic": t,
                "subject": row["subject"],
                "completed_count": 0,
                "skipped_count": 0,
                "missed_count": 0,
                "scheduled_count": 0,
                "last_completed_at": None,
            },
        )
        if row["status"] == "completed":
            bucket["completed_count"] += 1
            if not bucket["last_completed_at"] or (row["completed_at"] or "") > bucket["last_completed_at"]:
                bucket["last_completed_at"] = row["completed_at"]
        elif row["status"] == "skipped":
            bucket["skipped_count"] += 1
        elif row["status"] == "missed":
            bucket["missed_count"] += 1
        elif row["status"] == "scheduled":
            bucket["scheduled_count"] += 1

    return {
        "student_id": student_id,
        "total_records": len(history),
        "topic_frequency": sorted(freq.values(), key=lambda x: (-x["completed_count"], x["topic"])),
        "history": history,
    }
