"""Round 7 Learner Evidence Timeline and Progress Intelligence Service."""

from datetime import date, datetime, timedelta, timezone
from database import db_session
from services.learner_evidence_service import (
    LearnerEvidenceError,
    _collect_evidence_items,
    _normalize_timestamp_key,
    validate_evidence_filters,
)


def _extract_iso_date(ts_value):
    norm = _normalize_timestamp_key(ts_value)
    if len(norm) >= 10:
        try:
            return date.fromisoformat(norm[:10])
        except ValueError:
            return None
    return None


def compute_learning_consistency(items, *, start_date=None, end_date=None):
    """Compute explainable learning consistency and inactivity metrics."""
    active_dates = sorted({d for d in (_extract_iso_date(i["occurred_at"]) for i in items) if d is not None})
    if not active_dates:
        return {
            "has_recorded_activity": False,
            "data_status": "no_recorded_activity",
            "active_learning_days": 0,
            "total_window_days": 0,
            "activity_frequency_per_week": 0.0,
            "longest_streak_days": 0,
            "longest_inactivity_gap_days": 0,
            "inactivity_periods": [],
        }

    window_start = _extract_iso_date(start_date) if start_date else active_dates[0]
    window_end = _extract_iso_date(end_date) if end_date else active_dates[-1]
    if window_start is None:
        window_start = active_dates[0]
    if window_end is None or window_end < window_start:
        window_end = active_dates[-1]

    total_days = max(1, (window_end - window_start).days + 1)
    active_count = len(active_dates)
    freq_per_week = round((active_count / float(total_days)) * 7.0, 2)

    longest_streak = 1
    current_streak = 1
    longest_gap = 0
    inactivity_periods = []

    for idx in range(1, len(active_dates)):
        diff = (active_dates[idx] - active_dates[idx - 1]).days
        if diff == 1:
            current_streak += 1
            if current_streak > longest_streak:
                longest_streak = current_streak
        else:
            current_streak = 1
            gap_days = diff - 1
            if gap_days > longest_gap:
                longest_gap = gap_days
            if gap_days >= 3:
                inactivity_periods.append(
                    {
                        "start_date": (active_dates[idx - 1] + timedelta(days=1)).isoformat(),
                        "end_date": (active_dates[idx] - timedelta(days=1)).isoformat(),
                        "gap_days": gap_days,
                    }
                )

    return {
        "has_recorded_activity": True,
        "data_status": "active_history",
        "active_learning_days": active_count,
        "total_window_days": total_days,
        "activity_frequency_per_week": freq_per_week,
        "longest_streak_days": longest_streak,
        "longest_inactivity_gap_days": longest_gap,
        "inactivity_periods": inactivity_periods,
    }


def build_learner_timeline(
    db_path,
    student_id,
    *,
    page=1,
    limit=20,
    evidence_type=None,
    lesson_id=None,
    subject=None,
    start_date=None,
    end_date=None,
    sort_order="desc",
    include_recommendations=False,
):
    """Build a paginated chronological learning timeline grouped by date."""
    filters = validate_evidence_filters(
        evidence_type=evidence_type,
        lesson_id=lesson_id,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        sort_order=sort_order,
    )
    with db_session(db_path) as conn:
        all_items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=include_recommendations,
        )

    total_records = len(all_items)
    total_pages = (total_records + limit - 1) // limit if total_records > 0 else 0
    offset = (page - 1) * limit
    paged = all_items[offset : offset + limit]

    daily_groups = []
    buckets = {}
    for item in paged:
        day_key = _normalize_timestamp_key(item["occurred_at"])[:10] or "unknown"
        if day_key not in buckets:
            buckets[day_key] = {"date": day_key, "event_count": 0, "events": []}
            daily_groups.append(buckets[day_key])
        buckets[day_key]["event_count"] += 1
        buckets[day_key]["events"].append(item)

    return {
        "student_id": student_id,
        "filters": filters,
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "timeline_span": {
            "first_event_at": all_items[-1]["occurred_at"] if all_items and sort_order == "desc" else (all_items[0]["occurred_at"] if all_items else None),
            "latest_event_at": all_items[0]["occurred_at"] if all_items and sort_order == "desc" else (all_items[-1]["occurred_at"] if all_items else None),
        },
        "daily_groups": daily_groups,
        "events": paged,
    }


def _summarize_items(items, *, start_date=None, end_date=None):
    lessons_completed = 0
    lessons_in_progress = 0
    quiz_scores = []
    study_sessions_completed = 0
    study_time_minutes = 0
    goal_milestones_completed = 0
    notes_created = 0
    activity_events_count = 0
    active_recommendations_count = 0

    for item in items:
        et = item["evidence_type"]
        if et == "lesson_progress":
            if item["status"] == "completed":
                lessons_completed += 1
            elif item["status"] == "in_progress":
                lessons_in_progress += 1
        elif et == "quiz_attempt":
            if item["score_percent"] is not None:
                quiz_scores.append(item["score_percent"])
        elif et == "study_session":
            if item["status"] == "completed":
                study_sessions_completed += 1
            if item["duration_minutes"] is not None:
                study_time_minutes += int(item["duration_minutes"])
        elif et == "goal_milestone":
            if item["status"] == "completed":
                goal_milestones_completed += 1
        elif et == "student_note":
            notes_created += 1
        elif et == "activity_event":
            activity_events_count += 1
        elif et == "recommendation_signal":
            active_recommendations_count += 1

    consistency = compute_learning_consistency(
        [i for i in items if i["evidence_type"] != "recommendation_signal"],
        start_date=start_date,
        end_date=end_date,
    )
    avg_quiz = round(sum(quiz_scores) / len(quiz_scores), 2) if quiz_scores else None

    return {
        "total_evidence_count": len(items),
        "lessons_completed": lessons_completed,
        "lessons_in_progress": lessons_in_progress,
        "quizzes_attempted": len(quiz_scores),
        "average_quiz_score_percent": avg_quiz,
        "study_sessions_completed": study_sessions_completed,
        "study_time_minutes": study_time_minutes,
        "goal_milestones_completed": goal_milestones_completed,
        "notes_created": notes_created,
        "activity_events_count": activity_events_count,
        "active_recommendations_count": active_recommendations_count,
        "consistency": consistency,
    }


def get_learner_progress_summary(
    db_path,
    student_id,
    *,
    start_date=None,
    end_date=None,
    include_recommendations=True,
):
    """Compute a complete, explainable learning progress and consistency summary."""
    filters = validate_evidence_filters(start_date=start_date, end_date=end_date, sort_order="asc")
    with db_session(db_path) as conn:
        items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=include_recommendations,
        )
    summary = _summarize_items(items, start_date=filters["start_date"], end_date=filters["end_date"])
    return {
        "student_id": student_id,
        "filters": filters,
        **summary,
    }


def get_topic_learning_history(
    db_path,
    student_id,
    *,
    subject=None,
    start_date=None,
    end_date=None,
):
    """Build topic-level historical progression with assessment and progress deltas."""
    filters = validate_evidence_filters(
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        sort_order="asc",
    )
    with db_session(db_path) as conn:
        items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=True,
        )

    buckets = {}
    for item in items:
        subj = item["subject"] or "General"
        topic = item["topic"] or "General"
        key = (subj, topic)
        bucket = buckets.setdefault(
            key,
            {
                "subject": subj,
                "topic": topic,
                "quiz_scores": [],
                "progress_values": [],
                "study_time_minutes": 0,
                "notes_count": 0,
                "recommendations": [],
                "events": [],
            },
        )
        if item["evidence_type"] == "quiz_attempt" and item["score_percent"] is not None:
            bucket["quiz_scores"].append(item["score_percent"])
        elif item["evidence_type"] == "lesson_progress" and item["score_percent"] is not None:
            bucket["progress_values"].append(item["score_percent"])
        elif item["evidence_type"] == "study_session" and item["duration_minutes"] is not None:
            bucket["study_time_minutes"] += int(item["duration_minutes"])
        elif item["evidence_type"] == "student_note":
            bucket["notes_count"] += 1
        elif item["evidence_type"] == "recommendation_signal":
            bucket["recommendations"].append(
                {
                    "priority": item["status"],
                    "summary": item["summary"],
                    "reason": item["metadata"].get("reason"),
                }
            )
            continue

        bucket["events"].append(
            {
                "evidence_id": item["evidence_id"],
                "evidence_type": item["evidence_type"],
                "occurred_at": item["occurred_at"],
                "status": item["status"],
                "score_percent": item["score_percent"],
                "summary": item["summary"],
            }
        )

    topics = []
    for bucket in buckets.values():
        q_scores = bucket["quiz_scores"]
        p_vals = bucket["progress_values"]
        avg_quiz = round(sum(q_scores) / len(q_scores), 2) if q_scores else None
        first_quiz = q_scores[0] if q_scores else None
        latest_quiz = q_scores[-1] if q_scores else None
        quiz_delta = round(latest_quiz - first_quiz, 2) if len(q_scores) >= 2 else None

        if avg_quiz is None:
            strength = "unassessed"
        elif avg_quiz >= 80.0:
            strength = "strong"
        elif avg_quiz >= 60.0:
            strength = "developing"
        else:
            strength = "needs_attention"

        topics.append(
            {
                "subject": bucket["subject"],
                "topic": bucket["topic"],
                "event_count": len(bucket["events"]),
                "quiz_attempts": len(q_scores),
                "first_quiz_score_percent": first_quiz,
                "latest_quiz_score_percent": latest_quiz,
                "average_quiz_score_percent": avg_quiz,
                "quiz_score_delta": quiz_delta,
                "latest_progress_percent": p_vals[-1] if p_vals else None,
                "study_time_minutes": bucket["study_time_minutes"],
                "notes_count": bucket["notes_count"],
                "strength_classification": strength,
                "related_recommendations": bucket["recommendations"],
                "events": bucket["events"],
            }
        )

    topics.sort(key=lambda t: (-t["event_count"], t["subject"], t["topic"]))
    return {
        "student_id": student_id,
        "topic_count": len(topics),
        "topics": topics,
    }


def compare_learner_progress_periods(
    db_path,
    student_id,
    *,
    start_date=None,
    end_date=None,
    compare_start_date=None,
    compare_end_date=None,
):
    """Compare current period learning progress against a previous period."""
    if (start_date and not end_date) or (end_date and not start_date):
        raise LearnerEvidenceError("Both 'start_date' and 'end_date' must be provided together", 400)
    if (compare_start_date and not compare_end_date) or (compare_end_date and not compare_start_date):
        raise LearnerEvidenceError(
            "Both 'compare_start_date' and 'compare_end_date' must be provided together", 400
        )

    if start_date and end_date:
        cur_filters = validate_evidence_filters(start_date=start_date, end_date=end_date, sort_order="asc")
        cur_start_d = _extract_iso_date(cur_filters["start_date"])
        cur_end_d = _extract_iso_date(cur_filters["end_date"])
    else:
        cur_end_d = datetime.now(timezone.utc).date()
        cur_start_d = cur_end_d - timedelta(days=13)
        cur_filters = validate_evidence_filters(
            start_date=cur_start_d.isoformat(),
            end_date=cur_end_d.isoformat(),
            sort_order="asc",
        )

    if compare_start_date and compare_end_date:
        prev_filters = validate_evidence_filters(
            start_date=compare_start_date,
            end_date=compare_end_date,
            sort_order="asc",
        )
    else:
        span_days = max(1, (cur_end_d - cur_start_d).days + 1)
        prev_end_d = cur_start_d - timedelta(days=1)
        prev_start_d = prev_end_d - timedelta(days=span_days - 1)
        prev_filters = validate_evidence_filters(
            start_date=prev_start_d.isoformat(),
            end_date=prev_end_d.isoformat(),
            sort_order="asc",
        )

    with db_session(db_path) as conn:
        cur_items = _collect_evidence_items(conn, student_id, cur_filters, include_recommendations=False)
        prev_items = _collect_evidence_items(conn, student_id, prev_filters, include_recommendations=False)

    cur_summary = _summarize_items(cur_items, start_date=cur_filters["start_date"], end_date=cur_filters["end_date"])
    prev_summary = _summarize_items(prev_items, start_date=prev_filters["start_date"], end_date=prev_filters["end_date"])

    cur_avg = cur_summary["average_quiz_score_percent"]
    prev_avg = prev_summary["average_quiz_score_percent"]
    quiz_delta = round(cur_avg - prev_avg, 2) if (cur_avg is not None and prev_avg is not None) else None

    return {
        "student_id": student_id,
        "current_period": {
            "start_date": cur_filters["start_date"],
            "end_date": cur_filters["end_date"],
            **cur_summary,
        },
        "previous_period": {
            "start_date": prev_filters["start_date"],
            "end_date": prev_filters["end_date"],
            **prev_summary,
        },
        "deltas": {
            "total_evidence_delta": cur_summary["total_evidence_count"] - prev_summary["total_evidence_count"],
            "lessons_completed_delta": cur_summary["lessons_completed"] - prev_summary["lessons_completed"],
            "quizzes_attempted_delta": cur_summary["quizzes_attempted"] - prev_summary["quizzes_attempted"],
            "average_quiz_score_delta": quiz_delta,
            "study_time_minutes_delta": cur_summary["study_time_minutes"] - prev_summary["study_time_minutes"],
            "active_learning_days_delta": (
                cur_summary["consistency"]["active_learning_days"]
                - prev_summary["consistency"]["active_learning_days"]
            ),
        },
    }
