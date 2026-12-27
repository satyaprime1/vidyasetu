"""Deterministic, explainable study plan generator with preview and capacity checks."""

from datetime import date, datetime, timedelta, timezone
from database import db_session, db_transaction
from services.revision_scheduler_service import (
    RevisionSchedulerError,
    _parse_date,
    _utc_now_iso,
)
from services.study_planner import StudyPlannerError


def generate_study_plan_proposal(
    db_path,
    student_id,
    *,
    title,
    start_date,
    end_date,
    daily_study_minutes=60,
    session_duration_minutes=30,
    lesson_ids=None,
    include_due_revisions=True,
    save=False,
    allow_partial=False,
):
    """Build a deterministic study + revision plan without exceeding daily study limits."""
    if not isinstance(title, str) or not title.strip():
        raise StudyPlannerError("'title' must be a non-empty string", 400, "invalid_title")
    if isinstance(daily_study_minutes, bool) or not isinstance(daily_study_minutes, int) or daily_study_minutes < 15 or daily_study_minutes > 480:
        raise StudyPlannerError(
            "'daily_study_minutes' must be an integer between 15 and 480", 400, "invalid_duration"
        )
    if isinstance(session_duration_minutes, bool) or not isinstance(session_duration_minutes, int) or session_duration_minutes < 15 or session_duration_minutes > daily_study_minutes:
        raise StudyPlannerError(
            "'session_duration_minutes' must be between 15 and daily_study_minutes",
            400,
            "invalid_duration",
        )

    start_d = _parse_date(start_date, "start_date")
    end_d = _parse_date(end_date, "end_date")
    if end_d < start_d:
        raise StudyPlannerError("'end_date' cannot be before 'start_date'", 400, "invalid_date_range")
    total_days = (end_d - start_d).days + 1
    if total_days > 90:
        raise StudyPlannerError("Plan generation window cannot exceed 90 days", 400, "window_too_large")

    with db_session(db_path) as conn:
        # 1. Gather candidate lessons (requested or incomplete)
        if lesson_ids is not None:
            if not isinstance(lesson_ids, list) or not all(isinstance(x, int) and not isinstance(x, bool) and x > 0 for x in lesson_ids):
                raise StudyPlannerError("'lesson_ids' must be a list of positive integers", 400, "invalid_lesson_ids")
            if lesson_ids:
                placeholders = ",".join("?" for _ in lesson_ids)
                lesson_rows = conn.execute(
                    f"SELECT id, title, subject FROM lessons WHERE id IN ({placeholders}) ORDER BY id ASC;",
                    lesson_ids,
                ).fetchall()
                if len(lesson_rows) != len(set(lesson_ids)):
                    raise StudyPlannerError("One or more requested lessons do not exist", 404, "lesson_not_found")
            else:
                lesson_rows = []
        else:
            lesson_rows = conn.execute(
                """
                SELECT l.id, l.title, l.subject
                FROM lessons l
                LEFT JOIN learning_progress lp
                    ON lp.lesson_id = l.id AND lp.student_id = ?
                WHERE COALESCE(lp.status, 'not_started') != 'completed'
                ORDER BY l.id ASC
                LIMIT 20;
                """,
                (student_id,),
            ).fetchall()

        # 2. Gather due/scheduled revisions if requested
        revision_rows = []
        if include_due_revisions:
            revision_rows = conn.execute(
                """
                SELECT id, lesson_id, topic, subject, scheduled_date
                FROM revision_schedule
                WHERE student_id = ? AND status = 'scheduled' AND scheduled_date <= ?
                ORDER BY scheduled_date ASC, id ASC;
                """,
                (student_id, end_d.isoformat()),
            ).fetchall()

        # 3. Account for already scheduled study sessions in the window
        existing_rows = conn.execute(
            """
            SELECT scheduled_date, planned_duration_minutes, lesson_id
            FROM study_sessions
            WHERE student_id = ? AND scheduled_date BETWEEN ? AND ?
              AND status IN ('scheduled', 'in_progress', 'paused');
            """,
            (student_id, start_d.isoformat(), end_d.isoformat()),
        ).fetchall()

    used_minutes_by_day = {}
    already_scheduled_lessons = set()
    for row in existing_rows:
        d_str = row["scheduled_date"]
        used_minutes_by_day[d_str] = used_minutes_by_day.get(d_str, 0) + int(row["planned_duration_minutes"])
        if row["lesson_id"] is not None:
            already_scheduled_lessons.add(row["lesson_id"])

    candidate_tasks = []
    for rev in revision_rows:
        candidate_tasks.append(
            {
                "task_type": "revision",
                "lesson_id": rev["lesson_id"],
                "subject_or_topic": f"Revision: {rev['topic']}",
                "duration_minutes": min(session_duration_minutes, 30),
                "source_revision_id": rev["id"],
            }
        )
    for l_row in lesson_rows:
        if l_row["id"] in already_scheduled_lessons:
            continue
        candidate_tasks.append(
            {
                "task_type": "lesson",
                "lesson_id": l_row["id"],
                "subject_or_topic": l_row["title"],
                "duration_minutes": session_duration_minutes,
                "source_revision_id": None,
            }
        )

    day_list = [(start_d + timedelta(days=i)).isoformat() for i in range(total_days)]
    scheduled_sessions = []
    conflicts = []

    for task in candidate_tasks:
        placed = False
        for d_str in day_list:
            used = used_minutes_by_day.get(d_str, 0)
            if used + task["duration_minutes"] <= daily_study_minutes:
                start_hour = 9 + (used // 60)
                start_min = used % 60
                scheduled_sessions.append(
                    {
                        "scheduled_date": d_str,
                        "start_time": f"{min(start_hour, 22):02d}:{start_min:02d}",
                        "planned_duration_minutes": task["duration_minutes"],
                        "lesson_id": task["lesson_id"],
                        "subject_or_topic": task["subject_or_topic"],
                        "task_type": task["task_type"],
                        "source_revision_id": task["source_revision_id"],
                    }
                )
                used_minutes_by_day[d_str] = used + task["duration_minutes"]
                placed = True
                break
        if not placed:
            conflicts.append(
                {
                    "subject_or_topic": task["subject_or_topic"],
                    "task_type": task["task_type"],
                    "reason": "Insufficient daily study capacity within selected date range",
                }
            )

    fits_deadline = len(conflicts) == 0
    saved_plan_id = None

    if save:
        if not fits_deadline and not allow_partial:
            raise StudyPlannerError(
                "Requested tasks exceed daily study capacity before deadline; pass allow_partial=true or extend end_date",
                409,
                "insufficient_capacity",
            )
        now_iso = _utc_now_iso()
        target_minutes = sum(s["planned_duration_minutes"] for s in scheduled_sessions) or daily_study_minutes
        target_lessons = max(1, sum(1 for s in scheduled_sessions if s["task_type"] == "lesson"))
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
                    title.strip(),
                    "Generated deterministic study and revision plan",
                    start_d.isoformat(),
                    end_d.isoformat(),
                    target_lessons,
                    target_minutes,
                    now_iso,
                    now_iso,
                ),
            )
            saved_plan_id = cur.lastrowid
            for sess in scheduled_sessions:
                conn.execute(
                    """
                    INSERT INTO study_sessions (
                        student_id, plan_id, lesson_id, subject_or_topic,
                        scheduled_date, start_time, planned_duration_minutes,
                        status, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?);
                    """,
                    (
                        student_id,
                        saved_plan_id,
                        sess["lesson_id"],
                        sess["subject_or_topic"],
                        sess["scheduled_date"],
                        sess["start_time"],
                        sess["planned_duration_minutes"],
                        now_iso,
                        now_iso,
                    ),
                )

    return {
        "student_id": student_id,
        "preview_only": not save,
        "saved_plan_id": saved_plan_id,
        "title": title.strip(),
        "start_date": start_d.isoformat(),
        "end_date": end_d.isoformat(),
        "daily_study_minutes": daily_study_minutes,
        "fits_deadline": fits_deadline,
        "scheduled_count": len(scheduled_sessions),
        "conflict_count": len(conflicts),
        "scheduled_sessions": scheduled_sessions,
        "scheduling_conflicts": conflicts,
    }
