"""Personalized study plan, goal definition, and session scheduling service."""

from datetime import date, datetime, time as dt_time, timedelta, timezone
import re
from database import db_session, db_transaction

VALID_PLAN_STATUSES = frozenset({"active", "completed", "paused", "archived"})
PLAN_TRANSITIONS = {
    "active": frozenset({"active", "paused", "completed", "archived"}),
    "paused": frozenset({"paused", "active", "completed", "archived"}),
    "completed": frozenset({"completed", "archived"}),
    "archived": frozenset({"archived"}),
}

VALID_SESSION_STATUSES = frozenset(
    {"scheduled", "in_progress", "paused", "completed", "skipped", "cancelled"}
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class StudyPlannerError(Exception):
    """Domain validation, ownership, or state-transition error."""

    def __init__(self, message, status_code=400, code="study_planner_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _parse_date(value, field_name):
    if not isinstance(value, str) or not DATE_RE.match(value.strip()):
        raise StudyPlannerError(
            f"'{field_name}' must be a valid YYYY-MM-DD date", 400, "invalid_date"
        )
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise StudyPlannerError(
            f"'{field_name}' is not a valid calendar date", 400, "invalid_date"
        ) from exc


def _parse_time_str(value, field_name="start_time"):
    if not isinstance(value, str) or not TIME_RE.match(value.strip()):
        raise StudyPlannerError(
            f"'{field_name}' must be a valid HH:MM 24-hour time", 400, "invalid_time"
        )
    return value.strip()


def _time_to_minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _parse_int_range(value, field_name, min_val, max_val):
    if isinstance(value, bool) or not isinstance(value, int):
        raise StudyPlannerError(
            f"'{field_name}' must be an integer between {min_val} and {max_val}",
            400,
            "invalid_integer",
        )
    if value < min_val or value > max_val:
        raise StudyPlannerError(
            f"'{field_name}' must be between {min_val} and {max_val}",
            400,
            "out_of_range",
        )
    return value


def _parse_iso_dt(value):
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def create_study_plan(db_path, student_id, data):
    """Create a study plan and optional daily/weekly learning goals atomically."""
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise StudyPlannerError("'title' must be a non-empty string", 400, "invalid_title")
    title = title.strip()

    description = data.get("description")
    if description is not None and not isinstance(description, str):
        raise StudyPlannerError("'description' must be a string", 400, "invalid_description")
    description = description.strip() if isinstance(description, str) else None

    start_dt = _parse_date(data.get("start_date"), "start_date")
    end_dt = _parse_date(data.get("end_date"), "end_date")
    if end_dt < start_dt:
        raise StudyPlannerError(
            "'end_date' cannot be earlier than 'start_date'", 400, "invalid_date_range"
        )

    target_lessons = _parse_int_range(
        data.get("target_lessons", 5), "target_lessons", 1, 500
    )
    target_study_minutes = _parse_int_range(
        data.get("target_study_minutes", 150), "target_study_minutes", 5, 20000
    )

    goals = data.get("goals") or {}
    if not isinstance(goals, dict):
        raise StudyPlannerError("'goals' must be an object", 400, "invalid_goals")

    daily_lesson_target = _parse_int_range(
        goals.get("daily_lesson_target", 1), "daily_lesson_target", 1, 50
    )
    weekly_lesson_target = _parse_int_range(
        goals.get("weekly_lesson_target", max(5, daily_lesson_target)),
        "weekly_lesson_target",
        1,
        200,
    )
    daily_study_minutes = _parse_int_range(
        goals.get("daily_study_minutes", 30), "daily_study_minutes", 5, 600
    )
    weekly_study_minutes = _parse_int_range(
        goals.get("weekly_study_minutes", max(180, daily_study_minutes)),
        "weekly_study_minutes",
        5,
        4200,
    )
    target_quiz_score = goals.get("target_quiz_score")
    if target_quiz_score is not None:
        target_quiz_score = _parse_int_range(
            target_quiz_score, "target_quiz_score", 0, 100
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        cur = conn.execute(
            """
            INSERT INTO study_plans (
                student_id, title, description, start_date, end_date,
                target_lessons, target_study_minutes, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?);
            """,
            (
                student_id,
                title,
                description,
                start_dt.isoformat(),
                end_dt.isoformat(),
                target_lessons,
                target_study_minutes,
                now_iso,
                now_iso,
            ),
        )
        plan_id = cur.lastrowid

        conn.execute(
            """
            INSERT INTO study_goals (
                student_id, plan_id, daily_lesson_target, weekly_lesson_target,
                daily_study_minutes, weekly_study_minutes, target_quiz_score,
                is_active, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?);
            """,
            (
                student_id,
                plan_id,
                daily_lesson_target,
                weekly_lesson_target,
                daily_study_minutes,
                weekly_study_minutes,
                target_quiz_score,
                now_iso,
                now_iso,
            ),
        )

        plan_row = conn.execute(
            "SELECT * FROM study_plans WHERE id = ?;", (plan_id,)
        ).fetchone()
        goal_row = conn.execute(
            "SELECT * FROM study_goals WHERE plan_id = ?;", (plan_id,)
        ).fetchone()

    plan_dict = dict(plan_row)
    plan_dict["goals"] = dict(goal_row)
    return plan_dict


def list_student_study_plans(db_path, student_id, status=None):
    """List study plans for a student with optional status filter."""
    if status is not None and status not in VALID_PLAN_STATUSES:
        raise StudyPlannerError(
            "Invalid plan status filter", 400, "invalid_status"
        )
    params = [student_id]
    where = "student_id = ?"
    if status is not None:
        where += " AND status = ?"
        params.append(status)

    with db_session(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM study_plans WHERE {where} ORDER BY start_date DESC, id DESC;",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def _get_owned_plan(conn, plan_id, student_id, is_admin=False):
    row = conn.execute(
        "SELECT * FROM study_plans WHERE id = ?;", (plan_id,)
    ).fetchone()
    if not row:
        raise StudyPlannerError("Study plan not found", 404, "plan_not_found")
    if not is_admin and row["student_id"] != student_id:
        raise StudyPlannerError(
            "Forbidden: cannot access another student's study plan",
            403,
            "forbidden",
        )
    return row


def get_study_plan(db_path, plan_id, student_id, is_admin=False):
    """Retrieve one study plan with its associated goals."""
    with db_session(db_path) as conn:
        plan_row = _get_owned_plan(conn, plan_id, student_id, is_admin=is_admin)
        goal_row = conn.execute(
            "SELECT * FROM study_goals WHERE plan_id = ? ORDER BY id DESC LIMIT 1;",
            (plan_id,),
        ).fetchone()
    result = dict(plan_row)
    result["goals"] = dict(goal_row) if goal_row else None
    return result


def update_study_plan(db_path, plan_id, student_id, data, is_admin=False):
    """Safely update plan fields and validate status transitions."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        existing = _get_owned_plan(conn, plan_id, student_id, is_admin=is_admin)

        new_title = existing["title"]
        if "title" in data:
            if not isinstance(data["title"], str) or not data["title"].strip():
                raise StudyPlannerError("'title' must be a non-empty string", 400)
            new_title = data["title"].strip()

        new_desc = existing["description"]
        if "description" in data:
            if data["description"] is not None and not isinstance(data["description"], str):
                raise StudyPlannerError("'description' must be a string or null", 400)
            new_desc = data["description"].strip() if isinstance(data["description"], str) else None

        new_start = (
            _parse_date(data["start_date"], "start_date").isoformat()
            if "start_date" in data
            else existing["start_date"]
        )
        new_end = (
            _parse_date(data["end_date"], "end_date").isoformat()
            if "end_date" in data
            else existing["end_date"]
        )
        if date.fromisoformat(new_end) < date.fromisoformat(new_start):
            raise StudyPlannerError("'end_date' cannot be earlier than 'start_date'", 400)

        new_target_lessons = (
            _parse_int_range(data["target_lessons"], "target_lessons", 1, 500)
            if "target_lessons" in data
            else existing["target_lessons"]
        )
        new_target_minutes = (
            _parse_int_range(data["target_study_minutes"], "target_study_minutes", 5, 20000)
            if "target_study_minutes" in data
            else existing["target_study_minutes"]
        )

        new_status = existing["status"]
        if "status" in data:
            cand = data["status"]
            if cand not in VALID_PLAN_STATUSES:
                raise StudyPlannerError("Invalid study plan status", 400)
            if cand not in PLAN_TRANSITIONS[existing["status"]]:
                raise StudyPlannerError(
                    f"Cannot transition study plan from '{existing['status']}' to '{cand}'",
                    409,
                    "invalid_transition",
                )
            new_status = cand

        conn.execute(
            """
            UPDATE study_plans
            SET title = ?, description = ?, start_date = ?, end_date = ?,
                target_lessons = ?, target_study_minutes = ?, status = ?, updated_at = ?
            WHERE id = ?;
            """,
            (
                new_title,
                new_desc,
                new_start,
                new_end,
                new_target_lessons,
                new_target_minutes,
                new_status,
                now_iso,
                plan_id,
            ),
        )
        updated = conn.execute(
            "SELECT * FROM study_plans WHERE id = ?;", (plan_id,)
        ).fetchone()
    return dict(updated)


def _check_session_overlap(
    conn, student_id, scheduled_date, start_time, planned_duration, exclude_session_id=None
):
    new_start = _time_to_minutes(start_time)
    new_end = new_start + planned_duration
    rows = conn.execute(
        """
        SELECT id, start_time, planned_duration_minutes
        FROM study_sessions
        WHERE student_id = ?
          AND scheduled_date = ?
          AND status IN ('scheduled', 'in_progress', 'paused');
        """,
        (student_id, scheduled_date),
    ).fetchall()
    for r in rows:
        if exclude_session_id is not None and r["id"] == exclude_session_id:
            continue
        ex_start = _time_to_minutes(r["start_time"])
        ex_end = ex_start + int(r["planned_duration_minutes"])
        if new_start < ex_end and ex_start < new_end:
            raise StudyPlannerError(
                "Scheduled session overlaps with an existing active session",
                409,
                "session_overlap",
            )


def create_study_session(
    db_path, plan_id, student_id, data, is_admin=False, min_minutes=5, max_minutes=480
):
    """Schedule a study session inside an owned study plan."""
    scheduled_date = _parse_date(data.get("scheduled_date"), "scheduled_date").isoformat()
    start_time = _parse_time_str(data.get("start_time"), "start_time")
    planned_duration = _parse_int_range(
        data.get("planned_duration_minutes"),
        "planned_duration_minutes",
        min_minutes,
        max_minutes,
    )
    subject_or_topic = data.get("subject_or_topic")
    if not isinstance(subject_or_topic, str) or not subject_or_topic.strip():
        raise StudyPlannerError(
            "'subject_or_topic' must be a non-empty string", 400, "invalid_topic"
        )
    subject_or_topic = subject_or_topic.strip()

    lesson_id = data.get("lesson_id")
    if lesson_id is not None:
        lesson_id = _parse_int_range(lesson_id, "lesson_id", 1, 10**9)

    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        plan_row = _get_owned_plan(conn, plan_id, student_id, is_admin=is_admin)
        if plan_row["status"] in ("archived", "completed"):
            raise StudyPlannerError(
                f"Cannot schedule sessions on a '{plan_row['status']}' plan",
                409,
                "plan_closed",
            )

        if lesson_id is not None:
            lesson_exists = conn.execute(
                "SELECT 1 FROM lessons WHERE id = ?;", (lesson_id,)
            ).fetchone()
            if not lesson_exists:
                raise StudyPlannerError(
                    f"Lesson {lesson_id} not found", 404, "lesson_not_found"
                )

        _check_session_overlap(
            conn, plan_row["student_id"], scheduled_date, start_time, planned_duration
        )

        cur = conn.execute(
            """
            INSERT INTO study_sessions (
                student_id, plan_id, lesson_id, subject_or_topic,
                scheduled_date, start_time, planned_duration_minutes,
                status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?);
            """,
            (
                plan_row["student_id"],
                plan_id,
                lesson_id,
                subject_or_topic,
                scheduled_date,
                start_time,
                planned_duration,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute(
            "SELECT * FROM study_sessions WHERE id = ?;", (cur.lastrowid,)
        ).fetchone()
    return dict(row)


def list_plan_sessions(
    db_path, plan_id, student_id, is_admin=False, status=None, page=1, limit=20
):
    """List paginated study sessions for a study plan."""
    if status is not None and status not in VALID_SESSION_STATUSES:
        raise StudyPlannerError("Invalid session status filter", 400)
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        _get_owned_plan(conn, plan_id, student_id, is_admin=is_admin)
        where = "plan_id = ?"
        params = [plan_id]
        if status is not None:
            where += " AND status = ?"
            params.append(status)

        total = conn.execute(
            f"SELECT COUNT(*) FROM study_sessions WHERE {where};", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT * FROM study_sessions
            WHERE {where}
            ORDER BY scheduled_date ASC, start_time ASC, id ASC
            LIMIT ? OFFSET ?;
            """,
            [*params, limit, offset],
        ).fetchall()
    return {
        "sessions": [dict(r) for r in rows],
        "page": page,
        "limit": limit,
        "total_sessions": total,
    }


def _get_owned_session(conn, session_id, student_id, is_admin=False):
    row = conn.execute(
        "SELECT * FROM study_sessions WHERE id = ?;", (session_id,)
    ).fetchone()
    if not row:
        raise StudyPlannerError("Study session not found", 404, "session_not_found")
    if not is_admin and row["student_id"] != student_id:
        raise StudyPlannerError(
            "Forbidden: cannot access another student's study session",
            403,
            "forbidden",
        )
    return row


def update_study_session(
    db_path, session_id, student_id, data, is_admin=False, min_minutes=5, max_minutes=480
):
    """Reschedule or skip/cancel a non-completed study session."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        existing = _get_owned_session(conn, session_id, student_id, is_admin=is_admin)
        if existing["status"] in ("completed", "cancelled"):
            raise StudyPlannerError(
                f"Cannot modify a '{existing['status']}' study session",
                409,
                "session_immutable",
            )

        new_date = (
            _parse_date(data["scheduled_date"], "scheduled_date").isoformat()
            if "scheduled_date" in data
            else existing["scheduled_date"]
        )
        new_time = (
            _parse_time_str(data["start_time"], "start_time")
            if "start_time" in data
            else existing["start_time"]
        )
        new_dur = (
            _parse_int_range(
                data["planned_duration_minutes"],
                "planned_duration_minutes",
                min_minutes,
                max_minutes,
            )
            if "planned_duration_minutes" in data
            else int(existing["planned_duration_minutes"])
        )

        new_status = existing["status"]
        if "status" in data:
            cand = data["status"]
            if cand not in ("scheduled", "skipped", "cancelled"):
                raise StudyPlannerError(
                    "Use /start, /pause, /resume, or /complete for execution transitions",
                    400,
                    "invalid_status",
                )
            new_status = cand

        if new_status == "scheduled":
            _check_session_overlap(
                conn,
                existing["student_id"],
                new_date,
                new_time,
                new_dur,
                exclude_session_id=session_id,
            )

        conn.execute(
            """
            UPDATE study_sessions
            SET scheduled_date = ?, start_time = ?, planned_duration_minutes = ?,
                status = ?, updated_at = ?
            WHERE id = ?;
            """,
            (new_date, new_time, new_dur, new_status, now_iso, session_id),
        )
        updated = conn.execute(
            "SELECT * FROM study_sessions WHERE id = ?;", (session_id,)
        ).fetchone()
    return dict(updated)


def transition_study_session(
    db_path, session_id, student_id, action, is_admin=False, max_minutes=480
):
    """Execute start, pause, resume, or complete on a study session."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    with db_transaction(db_path, immediate=True) as conn:
        existing = _get_owned_session(conn, session_id, student_id, is_admin=is_admin)
        cur_status = existing["status"]

        if action == "start":
            if cur_status != "scheduled":
                raise StudyPlannerError(
                    f"Cannot start session in '{cur_status}' state",
                    409,
                    "invalid_transition",
                )
            conn.execute(
                """
                UPDATE study_sessions
                SET status = 'in_progress', started_at = ?, resumed_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (now_iso, now_iso, now_iso, session_id),
            )
        elif action == "pause":
            if cur_status != "in_progress":
                raise StudyPlannerError(
                    f"Cannot pause session in '{cur_status}' state",
                    409,
                    "invalid_transition",
                )
            anchor = existing["resumed_at"] or existing["started_at"] or now_iso
            elapsed = max(0, int((now - _parse_iso_dt(anchor)).total_seconds()))
            total_sec = int(existing["accumulated_seconds"] or 0) + elapsed
            conn.execute(
                """
                UPDATE study_sessions
                SET status = 'paused', accumulated_seconds = ?, resumed_at = NULL, updated_at = ?
                WHERE id = ?;
                """,
                (total_sec, now_iso, session_id),
            )
        elif action == "resume":
            if cur_status != "paused":
                raise StudyPlannerError(
                    f"Cannot resume session in '{cur_status}' state",
                    409,
                    "invalid_transition",
                )
            conn.execute(
                """
                UPDATE study_sessions
                SET status = 'in_progress', resumed_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (now_iso, now_iso, session_id),
            )
        elif action == "complete":
            if cur_status == "completed":
                raise StudyPlannerError(
                    "Study session is already completed",
                    409,
                    "already_completed",
                )
            if cur_status not in ("in_progress", "paused"):
                raise StudyPlannerError(
                    f"Session must be started before completion (current: '{cur_status}')",
                    409,
                    "invalid_transition",
                )
            total_sec = int(existing["accumulated_seconds"] or 0)
            if cur_status == "in_progress":
                anchor = existing["resumed_at"] or existing["started_at"] or now_iso
                total_sec += max(0, int((now - _parse_iso_dt(anchor)).total_seconds()))

            # Verified duration bounded by max_minutes to prevent artificial inflation
            verified_minutes = min(
                max_minutes,
                max(1, (total_sec + 59) // 60) if total_sec > 0 else 0,
            )
            conn.execute(
                """
                UPDATE study_sessions
                SET status = 'completed', accumulated_seconds = ?,
                    completed_at = ?, actual_study_minutes = ?,
                    resumed_at = NULL, updated_at = ?
                WHERE id = ?;
                """,
                (total_sec, now_iso, verified_minutes, now_iso, session_id),
            )
        else:
            raise StudyPlannerError(f"Unsupported session action '{action}'", 400)

        updated = conn.execute(
            "SELECT * FROM study_sessions WHERE id = ?;", (session_id,)
        ).fetchone()
    return dict(updated)


def get_upcoming_sessions(
    db_path, student_id, reference_date=None, reminder_lead_minutes=30
):
    """Return today's, upcoming, overdue, weekly schedule, and reminder timestamps."""
    ref_dt = (
        date.fromisoformat(reference_date)
        if reference_date
        else datetime.now(timezone.utc).date()
    )
    ref_iso = ref_dt.isoformat()
    week_end_iso = (ref_dt + timedelta(days=6)).isoformat()

    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM study_sessions
            WHERE student_id = ?
              AND status IN ('scheduled', 'in_progress', 'paused')
            ORDER BY scheduled_date ASC, start_time ASC, id ASC;
            """,
            (student_id,),
        ).fetchall()

    today_sessions = []
    upcoming_sessions = []
    overdue_sessions = []
    weekly_schedule = []
    reminders = []

    for r in rows:
        item = dict(r)
        s_date = item["scheduled_date"]
        if s_date < ref_iso:
            overdue_sessions.append(item)
        elif s_date == ref_iso:
            today_sessions.append(item)
        else:
            upcoming_sessions.append(item)

        if ref_iso <= s_date <= week_end_iso:
            weekly_schedule.append(item)

        if s_date >= ref_iso and item["status"] == "scheduled":
            hh, mm = map(int, item["start_time"].split(":"))
            sched_utc = datetime.combine(
                date.fromisoformat(s_date), dt_time(hh, mm, tzinfo=timezone.utc)
            )
            reminders.append(
                {
                    "session_id": item["id"],
                    "subject_or_topic": item["subject_or_topic"],
                    "scheduled_at": sched_utc.isoformat(),
                    "reminder_at": (
                        sched_utc - timedelta(minutes=reminder_lead_minutes)
                    ).isoformat(),
                    "reschedule_recommended": False,
                }
            )

    for ov in overdue_sessions:
        reminders.append(
            {
                "session_id": ov["id"],
                "subject_or_topic": ov["subject_or_topic"],
                "scheduled_at": f"{ov['scheduled_date']}T{ov['start_time']}:00+00:00",
                "reminder_at": datetime.now(timezone.utc).isoformat(),
                "reschedule_recommended": True,
            }
        )

    return {
        "student_id": student_id,
        "reference_date": ref_iso,
        "today_sessions": today_sessions,
        "upcoming_sessions": upcoming_sessions,
        "overdue_sessions": overdue_sessions,
        "weekly_schedule": weekly_schedule,
        "reminders": reminders,
    }
