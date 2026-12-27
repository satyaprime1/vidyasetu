"""Learning goal progress, study streak, adherence, and adaptive adjustment analytics."""

from datetime import date, datetime, timedelta, timezone
from database import db_session
from services.recommendation_service import generate_student_recommendations


def _iso_week_bounds(ref_date):
    monday = ref_date - timedelta(days=ref_date.weekday())
    sunday = monday + timedelta(days=6)
    return monday.isoformat(), sunday.isoformat()


def _compute_streaks(date_strings, ref_date):
    """Compute current and longest consecutive-day streaks from sorted unique YYYY-MM-DD dates."""
    if not date_strings:
        return 0, 0
    unique_dates = sorted({date.fromisoformat(d) for d in date_strings})

    longest = 1
    run = 1
    for idx in range(1, len(unique_dates)):
        if (unique_dates[idx] - unique_dates[idx - 1]).days == 1:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 1

    # Current streak is active if the latest activity is today or yesterday
    latest = unique_dates[-1]
    if (ref_date - latest).days > 1:
        current = 0
    else:
        current = 1
        for idx in range(len(unique_dates) - 1, 0, -1):
            if (unique_dates[idx] - unique_dates[idx - 1]).days == 1:
                current += 1
            else:
                break

    return current, longest


def get_student_study_goals_progress(db_path, student_id, reference_date=None):
    """Compute daily and weekly goal completion strictly from verified SQLite records."""
    ref_dt = (
        date.fromisoformat(reference_date)
        if reference_date
        else datetime.now(timezone.utc).date()
    )
    today_iso = ref_dt.isoformat()
    week_start_iso, week_end_iso = _iso_week_bounds(ref_dt)

    with db_session(db_path) as conn:
        goal_row = conn.execute(
            """
            SELECT g.*
            FROM study_goals g
            LEFT JOIN study_plans p ON p.id = g.plan_id
            WHERE g.student_id = ? AND g.is_active = 1
              AND (p.status IS NULL OR p.status = 'active')
            ORDER BY g.id DESC
            LIMIT 1;
            """,
            (student_id,),
        ).fetchone()

        daily_lessons = conn.execute(
            """
            SELECT COUNT(DISTINCT lesson_id)
            FROM learning_progress
            WHERE student_id = ?
              AND status = 'completed'
              AND substr(COALESCE(last_accessed_at, updated_at), 1, 10) = ?;
            """,
            (student_id, today_iso),
        ).fetchone()[0]

        weekly_lessons = conn.execute(
            """
            SELECT COUNT(DISTINCT lesson_id)
            FROM learning_progress
            WHERE student_id = ?
              AND status = 'completed'
              AND substr(COALESCE(last_accessed_at, updated_at), 1, 10) BETWEEN ? AND ?;
            """,
            (student_id, week_start_iso, week_end_iso),
        ).fetchone()[0]

        daily_minutes = conn.execute(
            """
            SELECT COALESCE(SUM(actual_study_minutes), 0)
            FROM study_sessions
            WHERE student_id = ?
              AND status = 'completed'
              AND substr(completed_at, 1, 10) = ?;
            """,
            (student_id, today_iso),
        ).fetchone()[0]

        weekly_minutes = conn.execute(
            """
            SELECT COALESCE(SUM(actual_study_minutes), 0)
            FROM study_sessions
            WHERE student_id = ?
              AND status = 'completed'
              AND substr(completed_at, 1, 10) BETWEEN ? AND ?;
            """,
            (student_id, week_start_iso, week_end_iso),
        ).fetchone()[0]

    if not goal_row:
        return {
            "student_id": student_id,
            "has_active_goals": False,
            "reference_date": today_iso,
            "daily": {
                "target_lessons": 0,
                "completed_lessons": daily_lessons,
                "remaining_lessons": 0,
                "target_study_minutes": 0,
                "recorded_study_minutes": daily_minutes,
                "completion_percent": 0.0,
                "status": "no_goals",
            },
            "weekly": {
                "target_lessons": 0,
                "completed_lessons": weekly_lessons,
                "remaining_lessons": 0,
                "target_study_minutes": 0,
                "recorded_study_minutes": weekly_minutes,
                "completion_percent": 0.0,
                "status": "no_goals",
            },
        }

    def _build_window(t_lessons, c_lessons, t_mins, r_mins):
        rem = max(0, t_lessons - c_lessons)
        lesson_ratio = min(1.0, c_lessons / t_lessons) if t_lessons > 0 else 0.0
        min_ratio = min(1.0, r_mins / t_mins) if t_mins > 0 else 0.0
        pct = round(((lesson_ratio + min_ratio) / 2.0) * 100.0, 2)
        if c_lessons >= t_lessons and r_mins >= t_mins:
            status = "achieved"
        elif pct >= 50.0:
            status = "on_track"
        else:
            status = "behind"
        return {
            "target_lessons": t_lessons,
            "completed_lessons": c_lessons,
            "remaining_lessons": rem,
            "target_study_minutes": t_mins,
            "recorded_study_minutes": r_mins,
            "completion_percent": pct,
            "status": status,
        }

    return {
        "student_id": student_id,
        "has_active_goals": True,
        "reference_date": today_iso,
        "target_quiz_score": goal_row["target_quiz_score"],
        "daily": _build_window(
            int(goal_row["daily_lesson_target"]),
            int(daily_lessons),
            int(goal_row["daily_study_minutes"]),
            int(daily_minutes),
        ),
        "weekly": _build_window(
            int(goal_row["weekly_lesson_target"]),
            int(weekly_lessons),
            int(goal_row["weekly_study_minutes"]),
            int(weekly_minutes),
        ),
    }


def get_student_study_analytics(
    db_path, student_id, reference_date=None, revision_threshold=60.0
):
    """Compute adherence, deduplicated streaks, subject summary, and adaptive plan adjustments."""
    ref_dt = (
        date.fromisoformat(reference_date)
        if reference_date
        else datetime.now(timezone.utc).date()
    )
    goals = get_student_study_goals_progress(
        db_path, student_id, reference_date=ref_dt.isoformat()
    )
    week_start_iso, week_end_iso = _iso_week_bounds(ref_dt)

    with db_session(db_path) as conn:
        session_counts = conn.execute(
            """
            SELECT
                COUNT(*) AS total_sessions,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_sessions,
                SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) AS skipped_sessions,
                SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_sessions,
                SUM(CASE WHEN status IN ('scheduled', 'in_progress', 'paused')
                          AND scheduled_date < ? THEN 1 ELSE 0 END) AS missed_sessions
            FROM study_sessions
            WHERE student_id = ?;
            """,
            (ref_dt.isoformat(), student_id),
        ).fetchone()

        verified_lessons_completed = conn.execute(
            "SELECT COUNT(*) FROM learning_progress WHERE student_id = ? AND status = 'completed';",
            (student_id,),
        ).fetchone()[0]

        # Deduplicated verified activity dates (progress completions + completed sessions)
        streak_rows = conn.execute(
            """
            SELECT substr(COALESCE(last_accessed_at, updated_at), 1, 10) AS act_date
            FROM learning_progress
            WHERE student_id = ? AND status = 'completed'
            UNION
            SELECT substr(completed_at, 1, 10) AS act_date
            FROM study_sessions
            WHERE student_id = ? AND status = 'completed' AND completed_at IS NOT NULL;
            """,
            (student_id, student_id),
        ).fetchall()
        active_dates = [r["act_date"] for r in streak_rows if r["act_date"]]

        subject_rows = conn.execute(
            """
            SELECT
                COALESCE(l.subject, s.subject_or_topic) AS subject,
                COUNT(DISTINCT s.id) AS scheduled_sessions,
                COUNT(DISTINCT CASE WHEN s.status = 'completed' THEN s.id END) AS completed_sessions,
                COUNT(DISTINCT CASE WHEN lp.status = 'completed' THEN lp.lesson_id END) AS completed_lessons
            FROM study_sessions s
            LEFT JOIN lessons l ON l.id = s.lesson_id
            LEFT JOIN learning_progress lp
                ON lp.lesson_id = s.lesson_id AND lp.student_id = s.student_id
            WHERE s.student_id = ?
            GROUP BY COALESCE(l.subject, s.subject_or_topic)
            ORDER BY subject ASC;
            """,
            (student_id,),
        ).fetchall()

        unfinished_planned_rows = conn.execute(
            """
            SELECT DISTINCT l.id AS lesson_id, l.title, l.subject
            FROM study_sessions s
            JOIN lessons l ON l.id = s.lesson_id
            LEFT JOIN learning_progress lp
                ON lp.lesson_id = l.id AND lp.student_id = s.student_id
            WHERE s.student_id = ?
              AND (lp.status IS NULL OR lp.status != 'completed')
            ORDER BY l.id ASC;
            """,
            (student_id,),
        ).fetchall()

        completed_planned_rows = conn.execute(
            """
            SELECT DISTINCT l.id AS lesson_id, l.title, l.subject
            FROM study_sessions s
            JOIN lessons l ON l.id = s.lesson_id
            JOIN learning_progress lp
                ON lp.lesson_id = l.id AND lp.student_id = s.student_id
            WHERE s.student_id = ? AND lp.status = 'completed'
            ORDER BY l.id ASC;
            """,
            (student_id,),
        ).fetchall()

        recs = generate_student_recommendations(
            conn, student_id, revision_threshold=revision_threshold
        )

    completed_cnt = int(session_counts["completed_sessions"] or 0)
    skipped_cnt = int(session_counts["skipped_sessions"] or 0)
    missed_cnt = int(session_counts["missed_sessions"] or 0)
    denominator = completed_cnt + skipped_cnt + missed_cnt
    adherence = round((completed_cnt / denominator) * 100.0, 2) if denominator > 0 else 0.0

    current_streak, longest_streak = _compute_streaks(active_dates, ref_dt)

    return {
        "student_id": student_id,
        "daily_goal": goals["daily"],
        "weekly_goal": goals["weekly"],
        "completed_scheduled_sessions": completed_cnt,
        "skipped_sessions": skipped_cnt,
        "cancelled_sessions": int(session_counts["cancelled_sessions"] or 0),
        "missed_sessions": missed_cnt,
        "total_verified_lessons_completed": int(verified_lessons_completed),
        "study_plan_adherence_percent": adherence,
        "current_study_streak_days": current_streak,
        "longest_study_streak_days": longest_streak,
        "streak_definition": "Consecutive UTC days with verified lesson completion or completed study session.",
        "weekly_performance_summary": {
            "week_start": week_start_iso,
            "week_end": week_end_iso,
            **goals["weekly"],
        },
        "subject_wise_summary": [dict(r) for r in subject_rows],
        "adaptive_adjustments": {
            "unfinished_planned_lessons": [dict(r) for r in unfinished_planned_rows],
            "completed_planned_lessons": [dict(r) for r in completed_planned_rows],
            "weak_topics": [
                rec
                for rec in recs.get("recommendations", [])
                if rec.get("priority") in ("high", "medium")
            ],
            "missed_sessions_count": missed_cnt,
            "weekly_goal_behind": (
                goals["has_active_goals"] and goals["weekly"]["status"] == "behind"
            ),
        },
    }
