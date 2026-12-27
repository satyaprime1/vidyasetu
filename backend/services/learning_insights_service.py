"""Student learning insights, trends, topic strengths/weaknesses, and cohort analytics."""

from datetime import date, datetime, timedelta, timezone
import threading
import time
from config import Config
from database import db_session

_CACHE_LOCK = threading.Lock()
_INSIGHTS_CACHE = {}
_MAX_CACHE_ENTRIES = 256


def invalidate_insights_cache(student_id=None):
    """Invalidate cached insights for one student or the entire bounded cache."""
    with _CACHE_LOCK:
        if student_id is None:
            _INSIGHTS_CACHE.clear()
        else:
            keys = [k for k in _INSIGHTS_CACHE if k[0] == student_id]
            for k in keys:
                _INSIGHTS_CACHE.pop(k, None)


def _cache_get(key, ttl_seconds):
    if ttl_seconds <= 0:
        return None
    now = time.monotonic()
    with _CACHE_LOCK:
        entry = _INSIGHTS_CACHE.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if now >= expires_at:
            _INSIGHTS_CACHE.pop(key, None)
            return None
        return value


def _cache_set(key, value, ttl_seconds):
    if ttl_seconds <= 0:
        return
    expires_at = time.monotonic() + ttl_seconds
    with _CACHE_LOCK:
        if len(_INSIGHTS_CACHE) >= _MAX_CACHE_ENTRIES:
            oldest_key = next(iter(_INSIGHTS_CACHE))
            _INSIGHTS_CACHE.pop(oldest_key, None)
        _INSIGHTS_CACHE[key] = (expires_at, value)


def _ref_date(reference_date=None):
    if reference_date:
        return date.fromisoformat(reference_date)
    return datetime.now(timezone.utc).date()


def get_student_learning_overview(
    db_path,
    student_id,
    activity_page=1,
    activity_limit=20,
    reference_date=None,
    cache_ttl_seconds=None,
):
    """Compute student learning overview, completion rates, period comparison, and paginated activity."""
    ttl = (
        float(Config.INSIGHTS_CACHE_TTL_SECONDS)
        if cache_ttl_seconds is None
        else float(cache_ttl_seconds)
    )
    ref_dt = _ref_date(reference_date)
    cache_key = (
        student_id,
        "overview",
        db_path,
        activity_page,
        activity_limit,
        ref_dt.isoformat(),
    )
    cached = _cache_get(cache_key, ttl)
    if cached is not None:
        return cached

    recent_start = (ref_dt - timedelta(days=6)).isoformat()
    prev_start = (ref_dt - timedelta(days=13)).isoformat()
    prev_end = (ref_dt - timedelta(days=7)).isoformat()
    ref_iso = ref_dt.isoformat()
    offset = (activity_page - 1) * activity_limit

    with db_session(db_path) as conn:
        totals = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM lessons) AS total_lessons,
                (SELECT COUNT(*) FROM learning_progress WHERE student_id = ? AND status = 'completed') AS completed_lessons,
                (SELECT COUNT(*) FROM learning_progress WHERE student_id = ? AND status = 'in_progress') AS in_progress_lessons,
                (SELECT COALESCE(SUM(revision_count), 0) FROM learning_progress WHERE student_id = ?) AS total_revisions,
                (SELECT COUNT(*) FROM quiz_attempts WHERE student_id = ? AND total_questions > 0) AS quiz_attempts,
                (SELECT COALESCE(AVG((score * 100.0) / total_questions), 0.0)
                 FROM quiz_attempts WHERE student_id = ? AND total_questions > 0) AS avg_quiz_score;
            """,
            (student_id, student_id, student_id, student_id, student_id),
        ).fetchone()

        act_summary = conn.execute(
            """
            SELECT
                COUNT(*) AS total_events,
                COUNT(DISTINCT substr(client_timestamp, 1, 10)) AS active_days,
                MIN(client_timestamp) AS first_activity_at,
                MAX(client_timestamp) AS last_activity_at,
                SUM(CASE WHEN substr(client_timestamp, 1, 10) = ? THEN 1 ELSE 0 END) AS daily_events,
                SUM(CASE WHEN substr(client_timestamp, 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS recent_7d_events,
                SUM(CASE WHEN substr(client_timestamp, 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS previous_7d_events,
                SUM(CASE WHEN substr(client_timestamp, 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS monthly_events
            FROM activity_events
            WHERE student_id = ?;
            """,
            (
                ref_iso,
                recent_start,
                ref_iso,
                prev_start,
                prev_end,
                (ref_dt - timedelta(days=29)).isoformat(),
                ref_iso,
                student_id,
            ),
        ).fetchone()

        lp_summary = conn.execute(
            """
            SELECT
                MAX(COALESCE(last_accessed_at, updated_at)) AS last_progress_at,
                SUM(CASE WHEN status = 'completed' AND substr(COALESCE(last_accessed_at, updated_at), 1, 10) = ? THEN 1 ELSE 0 END) AS daily_completed,
                SUM(CASE WHEN status = 'completed' AND substr(COALESCE(last_accessed_at, updated_at), 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS weekly_completed,
                SUM(CASE WHEN status = 'completed' AND substr(COALESCE(last_accessed_at, updated_at), 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS monthly_completed
            FROM learning_progress
            WHERE student_id = ?;
            """,
            (
                ref_iso,
                recent_start,
                ref_iso,
                (ref_dt - timedelta(days=29)).isoformat(),
                ref_iso,
                student_id,
            ),
        ).fetchone()

        incomplete_rows = conn.execute(
            """
            SELECT l.id AS lesson_id, l.title, l.subject,
                   COALESCE(lp.status, 'not_started') AS status,
                   COALESCE(lp.completion_percent, 0) AS completion_percent
            FROM lessons l
            LEFT JOIN learning_progress lp
                ON lp.lesson_id = l.id AND lp.student_id = ?
            WHERE lp.status IS NULL OR lp.status != 'completed'
            ORDER BY l.id ASC
            LIMIT 25;
            """,
            (student_id,),
        ).fetchall()

        recent_rows = conn.execute(
            """
            SELECT event_id, event_type, entity_type, entity_id, client_timestamp, sync_status
            FROM activity_events
            WHERE student_id = ?
            ORDER BY client_timestamp DESC, id DESC
            LIMIT ? OFFSET ?;
            """,
            (student_id, activity_limit, offset),
        ).fetchall()

    total_lessons = int(totals["total_lessons"] or 0)
    completed_lessons = int(totals["completed_lessons"] or 0)
    in_progress_lessons = int(totals["in_progress_lessons"] or 0)
    quiz_attempts = int(totals["quiz_attempts"] or 0)
    total_events = int(act_summary["total_events"] or 0)
    completion_rate = (
        round((completed_lessons / total_lessons) * 100.0, 2) if total_lessons > 0 else 0.0
    )
    avg_quiz = round(float(totals["avg_quiz_score"] or 0.0), 2) if quiz_attempts > 0 else 0.0
    has_activity = bool(
        completed_lessons > 0 or in_progress_lessons > 0 or quiz_attempts > 0 or total_events > 0
    )

    recent_7d = int(act_summary["recent_7d_events"] or 0)
    prev_7d = int(act_summary["previous_7d_events"] or 0)
    last_dates = []
    for ts in (act_summary["last_activity_at"], lp_summary["last_progress_at"]):
        if ts and isinstance(ts, str):
            try:
                last_dates.append(date.fromisoformat(ts[:10]))
            except ValueError:
                pass
    days_since_last = (ref_dt - max(last_dates)).days if last_dates else None
    stopped_progressing = bool(
        has_activity
        and days_since_last is not None
        and days_since_last >= int(Config.RISK_INACTIVITY_DAYS)
        and completed_lessons < total_lessons
    )

    result = {
        "student_id": student_id,
        "has_activity": has_activity,
        "stopped_progressing": stopped_progressing,
        "days_since_last_activity": days_since_last,
        "reference_date": ref_iso,
        "lesson_summary": {
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "in_progress_lessons": in_progress_lessons,
            "incomplete_lessons_count": max(0, total_lessons - completed_lessons),
            "completion_rate_percent": completion_rate,
            "total_revisions": int(totals["total_revisions"] or 0),
        },
        "quiz_summary": {
            "attempts_count": quiz_attempts,
            "average_score_percent": avg_quiz,
        },
        "activity_summary": {
            "total_events": total_events,
            "active_days": int(act_summary["active_days"] or 0),
            "first_activity_at": act_summary["first_activity_at"],
            "last_activity_at": act_summary["last_activity_at"],
        },
        "summaries": {
            "daily": {
                "date": ref_iso,
                "events_count": int(act_summary["daily_events"] or 0),
                "lessons_completed": int(lp_summary["daily_completed"] or 0),
            },
            "weekly": {
                "start_date": recent_start,
                "end_date": ref_iso,
                "events_count": recent_7d,
                "lessons_completed": int(lp_summary["weekly_completed"] or 0),
            },
            "monthly": {
                "start_date": (ref_dt - timedelta(days=29)).isoformat(),
                "end_date": ref_iso,
                "events_count": int(act_summary["monthly_events"] or 0),
                "lessons_completed": int(lp_summary["monthly_completed"] or 0),
            },
        },
        "period_comparison": {
            "recent_7_days_events": recent_7d,
            "previous_7_days_events": prev_7d,
            "event_delta": recent_7d - prev_7d,
        },
        "incomplete_lessons": [dict(r) for r in incomplete_rows],
        "recent_activity": {
            "page": activity_page,
            "limit": activity_limit,
            "total_events": total_events,
            "items": [dict(r) for r in recent_rows],
        },
    }
    _cache_set(cache_key, result, ttl)
    return result


def get_student_quiz_and_progress_trends(
    db_path, student_id, days=30, reference_date=None
):
    """Return chronological quiz performance trends and daily activity frequency."""
    ref_dt = _ref_date(reference_date)
    start_iso = (ref_dt - timedelta(days=days - 1)).isoformat()
    end_iso = ref_dt.isoformat()

    with db_session(db_path) as conn:
        quiz_rows = conn.execute(
            """
            SELECT
                substr(attempted_at, 1, 10) AS trend_date,
                COUNT(*) AS attempts,
                ROUND(AVG((score * 100.0) / total_questions), 2) AS avg_score_percent
            FROM quiz_attempts
            WHERE student_id = ?
              AND total_questions > 0
              AND substr(attempted_at, 1, 10) BETWEEN ? AND ?
            GROUP BY substr(attempted_at, 1, 10)
            ORDER BY trend_date ASC;
            """,
            (student_id, start_iso, end_iso),
        ).fetchall()

        activity_rows = conn.execute(
            """
            SELECT
                substr(client_timestamp, 1, 10) AS activity_date,
                COUNT(*) AS events_count
            FROM activity_events
            WHERE student_id = ?
              AND substr(client_timestamp, 1, 10) BETWEEN ? AND ?
            GROUP BY substr(client_timestamp, 1, 10)
            ORDER BY activity_date ASC;
            """,
            (student_id, start_iso, end_iso),
        ).fetchall()

    quiz_trends = [dict(r) for r in quiz_rows]
    if len(quiz_trends) < 2:
        direction = "insufficient_data"
    else:
        mid = len(quiz_trends) // 2
        first_avg = sum(r["avg_score_percent"] for r in quiz_trends[:mid]) / mid
        second_avg = sum(r["avg_score_percent"] for r in quiz_trends[mid:]) / (
            len(quiz_trends) - mid
        )
        diff = second_avg - first_avg
        if diff >= 5.0:
            direction = "improving"
        elif diff <= -5.0:
            direction = "declining"
        else:
            direction = "stable"

    return {
        "student_id": student_id,
        "window_days": days,
        "start_date": start_iso,
        "end_date": end_iso,
        "trend_direction": direction,
        "quiz_trends": quiz_trends,
        "activity_trends": [dict(r) for r in activity_rows],
    }


def get_student_topic_performance(db_path, student_id):
    """Aggregate subject/topic strengths, weaknesses, and incorrect-answer counts."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                l.subject,
                COUNT(DISTINCT l.id) AS total_lessons,
                COUNT(DISTINCT CASE WHEN lp.status = 'completed' THEN l.id END) AS completed_lessons,
                COALESCE(SUM(DISTINCT CASE WHEN lp.lesson_id = l.id THEN lp.revision_count ELSE 0 END), 0) AS revision_count,
                COUNT(DISTINCT qa.id) AS quiz_attempts,
                ROUND(AVG(CASE WHEN qa.total_questions > 0 THEN (qa.score * 100.0) / qa.total_questions END), 2) AS avg_quiz_score,
                COALESCE((
                    SELECT COUNT(*)
                    FROM quiz_responses qr
                    JOIN quiz_attempts qa2 ON qa2.id = qr.attempt_id
                    JOIN lessons l2 ON l2.id = qa2.lesson_id
                    WHERE qa2.student_id = ? AND l2.subject = l.subject AND qr.is_correct = 0
                ), 0) AS incorrect_responses
            FROM lessons l
            LEFT JOIN learning_progress lp
                ON lp.lesson_id = l.id AND lp.student_id = ?
            LEFT JOIN quiz_attempts qa
                ON qa.lesson_id = l.id AND qa.student_id = ?
            GROUP BY l.subject
            ORDER BY l.subject ASC;
            """,
            (student_id, student_id, student_id),
        ).fetchall()

    topics = []
    strengths = []
    weaknesses = []

    for r in rows:
        total = int(r["total_lessons"] or 0)
        comp = int(r["completed_lessons"] or 0)
        attempts = int(r["quiz_attempts"] or 0)
        avg_score = float(r["avg_quiz_score"]) if r["avg_quiz_score"] is not None else None
        incorrect = int(r["incorrect_responses"] or 0)
        comp_rate = round((comp / total) * 100.0, 2) if total > 0 else 0.0

        if attempts == 0 and comp == 0:
            label = "unattempted"
        elif (avg_score is not None and avg_score < 60.0) or incorrect >= 3:
            label = "weakness"
            weaknesses.append(r["subject"])
        elif (avg_score is not None and avg_score >= 75.0) or comp_rate >= 75.0:
            label = "strength"
            strengths.append(r["subject"])
        else:
            label = "developing"

        topics.append(
            {
                "subject": r["subject"],
                "total_lessons": total,
                "completed_lessons": comp,
                "completion_rate_percent": comp_rate,
                "quiz_attempts": attempts,
                "average_quiz_score": avg_score,
                "incorrect_responses": incorrect,
                "classification": label,
            }
        )

    return {
        "student_id": student_id,
        "topics": topics,
        "strengths": strengths,
        "weaknesses": weaknesses,
    }


def get_cohort_learning_overview(db_path, limit=50, offset=0):
    """Aggregate learning overview across enrolled/active students for authorized admins."""
    with db_session(db_path) as conn:
        total_lessons = conn.execute("SELECT COUNT(*) FROM lessons;").fetchone()[0]
        student_rows = conn.execute(
            """
            SELECT student_id FROM (
                SELECT student_id FROM auth_accounts WHERE role = 'student'
                UNION
                SELECT DISTINCT student_id FROM learning_progress
                UNION
                SELECT DISTINCT student_id FROM quiz_attempts
                UNION
                SELECT DISTINCT student_id FROM activity_events
            )
            ORDER BY student_id ASC
            LIMIT ? OFFSET ?;
            """,
            (limit, offset),
        ).fetchall()

        total_students = conn.execute(
            """
            SELECT COUNT(*) FROM (
                SELECT student_id FROM auth_accounts WHERE role = 'student'
                UNION
                SELECT DISTINCT student_id FROM learning_progress
                UNION
                SELECT DISTINCT student_id FROM quiz_attempts
                UNION
                SELECT DISTINCT student_id FROM activity_events
            );
            """
        ).fetchone()[0]

    students = []
    for r in student_rows:
        sid = r["student_id"]
        ov = get_student_learning_overview(db_path, sid, activity_limit=5)
        students.append(
            {
                "student_id": sid,
                "has_activity": ov["has_activity"],
                "completion_rate_percent": ov["lesson_summary"]["completion_rate_percent"],
                "average_quiz_score": ov["quiz_summary"]["average_score_percent"],
                "total_events": ov["activity_summary"]["total_events"],
                "last_activity_at": ov["activity_summary"]["last_activity_at"],
            }
        )

    return {
        "total_students": int(total_students),
        "total_lessons": int(total_lessons),
        "limit": limit,
        "offset": offset,
        "students": students,
    }
