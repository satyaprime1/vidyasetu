"""Deterministic study planning, goal, session, and revision analytics service."""

from datetime import datetime, timezone
from database import db_session
from services.revision_scheduler_service import _parse_date


def get_study_plan_analytics(
    db_path,
    student_id,
    *,
    start_date=None,
    end_date=None,
    reference_date=None,
):
    """Compute factual, non-judgmental planning and revision analytics."""
    ref_iso = (
        _parse_date(reference_date, "reference_date").isoformat()
        if reference_date
        else datetime.now(timezone.utc).date().isoformat()
    )
    start_iso = _parse_date(start_date, "start_date").isoformat() if start_date else None
    end_iso = _parse_date(end_date, "end_date").isoformat() if end_date else None

    with db_session(db_path) as conn:
        goals_rows = conn.execute(
            "SELECT is_active, target_quiz_score FROM study_goals WHERE student_id = ?;",
            (student_id,),
        ).fetchall()
        plans_rows = conn.execute(
            "SELECT status, end_date FROM study_plans WHERE student_id = ?;",
            (student_id,),
        ).fetchall()

        sess_clauses = ["student_id = ?"]
        sess_params = [student_id]
        if start_iso:
            sess_clauses.append("scheduled_date >= ?")
            sess_params.append(start_iso)
        if end_iso:
            sess_clauses.append("scheduled_date <= ?")
            sess_params.append(end_iso)

        session_rows = conn.execute(
            f"""
            SELECT status, scheduled_date, planned_duration_minutes, actual_study_minutes
            FROM study_sessions
            WHERE {' AND '.join(sess_clauses)};
            """,
            sess_params,
        ).fetchall()

        rev_clauses = ["student_id = ?"]
        rev_params = [student_id]
        if start_iso:
            rev_clauses.append("scheduled_date >= ?")
            rev_params.append(start_iso)
        if end_iso:
            rev_clauses.append("scheduled_date <= ?")
            rev_params.append(end_iso)

        rev_rows = conn.execute(
            f"""
            SELECT topic, subject, status, scheduled_date
            FROM revision_schedule
            WHERE {' AND '.join(rev_clauses)};
            """,
            rev_params,
        ).fetchall()

    total_records = len(goals_rows) + len(plans_rows) + len(session_rows) + len(rev_rows)
    if total_records == 0:
        data_status = "no_available_data"
    elif (
        sum(1 for s in session_rows if s["status"] == "completed") == 0
        and sum(1 for r in rev_rows if r["status"] == "completed") == 0
    ):
        data_status = "zero_recorded_activity"
    else:
        data_status = "active"

    plan_counts = {"active": 0, "completed": 0, "paused": 0, "archived": 0}
    for row in plans_rows:
        st = row["status"]
        plan_counts[st] = plan_counts.get(st, 0) + 1

    sess_completed = 0
    sess_pending = 0
    sess_overdue = 0
    planned_minutes = 0
    actual_minutes = 0
    for row in session_rows:
        planned_minutes += int(row["planned_duration_minutes"] or 0)
        if row["status"] == "completed":
            sess_completed += 1
            actual_minutes += int(row["actual_study_minutes"] or row["planned_duration_minutes"] or 0)
        elif row["status"] in ("scheduled", "in_progress", "paused"):
            sess_pending += 1
            if row["scheduled_date"] < ref_iso:
                sess_overdue += 1

    rev_upcoming = 0
    rev_overdue = 0
    rev_completed = 0
    rev_skipped = 0
    rev_missed = 0
    topic_freq = {}
    for row in rev_rows:
        st = row["status"]
        if st == "scheduled":
            if row["scheduled_date"] < ref_iso:
                rev_overdue += 1
            else:
                rev_upcoming += 1
        elif st == "completed":
            rev_completed += 1
        elif st == "skipped":
            rev_skipped += 1
        elif st == "missed":
            rev_missed += 1

        t_bucket = topic_freq.setdefault(
            row["topic"],
            {"topic": row["topic"], "subject": row["subject"], "total_revisions": 0, "completed_revisions": 0},
        )
        t_bucket["total_revisions"] += 1
        if st == "completed":
            t_bucket["completed_revisions"] += 1

    return {
        "student_id": student_id,
        "reference_date": ref_iso,
        "data_status": data_status,
        "goals": {
            "total_goals": len(goals_rows),
            "active_goals": sum(1 for g in goals_rows if g["is_active"]),
        },
        "study_plans": {
            "total_plans": len(plans_rows),
            **plan_counts,
        },
        "study_sessions": {
            "total_sessions": len(session_rows),
            "completed_sessions": sess_completed,
            "pending_sessions": sess_pending,
            "overdue_sessions": sess_overdue,
            "planned_study_minutes": planned_minutes,
            "actual_study_minutes": actual_minutes,
        },
        "revisions": {
            "total_revisions": len(rev_rows),
            "upcoming_revisions": rev_upcoming,
            "overdue_revisions": rev_overdue,
            "completed_revisions": rev_completed,
            "skipped_revisions": rev_skipped,
            "missed_revisions": rev_missed,
        },
        "topic_revision_frequency": sorted(
            topic_freq.values(), key=lambda x: (-x["total_revisions"], x["topic"])
        ),
    }
