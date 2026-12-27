"""Explainable early-warning learning risk classification engine."""

from datetime import date, datetime, timedelta, timezone
from config import Config
from database import db_session


def _resolve_thresholds(overrides=None):
    base = {
        "inactivity_days": int(Config.RISK_INACTIVITY_DAYS),
        "declining_quiz_drop": float(Config.RISK_DECLINING_QUIZ_DROP),
        "low_completion_percent": float(Config.RISK_LOW_COMPLETION_PERCENT),
        "min_quiz_attempts": int(Config.RISK_MIN_QUIZ_ATTEMPTS_FOR_TREND),
        "high_revision_count": int(Config.RISK_HIGH_REVISION_COUNT),
        "activity_drop_ratio": float(Config.RISK_ACTIVITY_DROP_RATIO),
    }
    if overrides:
        base.update(overrides)
    return base


def _parse_iso_date(ts_str):
    if not ts_str or not isinstance(ts_str, str):
        return None
    try:
        return date.fromisoformat(ts_str.strip()[:10])
    except ValueError:
        return None


def evaluate_student_learning_risk(
    db_path, student_id, thresholds=None, reference_date=None
):
    """Deterministically classify student learning risk into Low, Medium, or High."""
    cfg = _resolve_thresholds(thresholds)
    ref_dt = (
        date.fromisoformat(reference_date)
        if reference_date
        else datetime.now(timezone.utc).date()
    )
    ref_iso = ref_dt.isoformat()
    recent_start = (ref_dt - timedelta(days=6)).isoformat()
    prev_start = (ref_dt - timedelta(days=13)).isoformat()
    prev_end = (ref_dt - timedelta(days=7)).isoformat()

    with db_session(db_path) as conn:
        lp_row = conn.execute(
            """
            SELECT
                COUNT(*) AS touched_lessons,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_lessons,
                COALESCE(SUM(revision_count), 0) AS total_revisions,
                MAX(COALESCE(last_accessed_at, updated_at)) AS last_progress_at
            FROM learning_progress
            WHERE student_id = ?;
            """,
            (student_id,),
        ).fetchone()

        quiz_rows = conn.execute(
            """
            SELECT id, lesson_id, score, total_questions, attempted_at
            FROM quiz_attempts
            WHERE student_id = ? AND total_questions > 0
            ORDER BY attempted_at ASC, id ASC;
            """,
            (student_id,),
        ).fetchall()

        incorrect_count = conn.execute(
            """
            SELECT COUNT(*)
            FROM quiz_responses qr
            JOIN quiz_attempts qa ON qa.id = qr.attempt_id
            WHERE qa.student_id = ? AND qr.is_correct = 0;
            """,
            (student_id,),
        ).fetchone()[0]

        act_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_events,
                MAX(client_timestamp) AS last_event_at,
                SUM(CASE WHEN substr(client_timestamp, 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS recent_7d,
                SUM(CASE WHEN substr(client_timestamp, 1, 10) BETWEEN ? AND ? THEN 1 ELSE 0 END) AS prev_7d
            FROM activity_events
            WHERE student_id = ?;
            """,
            (recent_start, ref_iso, prev_start, prev_end, student_id),
        ).fetchone()

    touched = int(lp_row["touched_lessons"] or 0)
    completed = int(lp_row["completed_lessons"] or 0)
    revisions = int(lp_row["total_revisions"] or 0)
    total_events = int(act_row["total_events"] or 0)
    quiz_count = len(quiz_rows)

    if touched == 0 and quiz_count == 0 and total_events == 0:
        return {
            "student_id": student_id,
            "risk_level": "Low",
            "risk_score": 0,
            "insufficient_data": True,
            "needs_support": False,
            "indicators": [],
            "thresholds_used": cfg,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }

    indicators = []
    risk_score = 0

    # 1. Prolonged inactivity (only when prior activity exists)
    last_timestamps = [
        t
        for t in (
            act_row["last_event_at"],
            lp_row["last_progress_at"],
            quiz_rows[-1]["attempted_at"] if quiz_rows else None,
        )
        if t
    ]
    last_dates = [d for d in (_parse_iso_date(t) for t in last_timestamps) if d is not None]
    if last_dates:
        latest_date = max(last_dates)
        days_inactive = (ref_dt - latest_date).days
        if days_inactive >= cfg["inactivity_days"]:
            indicators.append(
                {
                    "code": "prolonged_inactivity",
                    "severity": "high" if days_inactive >= cfg["inactivity_days"] * 2 else "medium",
                    "evidence": f"No recorded learning activity for {days_inactive} days (last active {latest_date.isoformat()}).",
                    "timestamp": max(last_timestamps),
                }
            )
            risk_score += 30

    # 2. Declining quiz performance (requires min_quiz_attempts)
    if quiz_count >= cfg["min_quiz_attempts"]:
        scores = [(r["score"] * 100.0) / r["total_questions"] for r in quiz_rows]
        mid = len(scores) // 2
        early_avg = sum(scores[:mid]) / mid
        recent_avg = sum(scores[mid:]) / (len(scores) - mid)
        drop = round(early_avg - recent_avg, 2)
        if drop >= cfg["declining_quiz_drop"]:
            indicators.append(
                {
                    "code": "declining_quiz_performance",
                    "severity": "high",
                    "evidence": f"Quiz average dropped by {drop}% (from {round(early_avg, 2)}% to {round(recent_avg, 2)}%).",
                    "timestamp": quiz_rows[-1]["attempted_at"],
                }
            )
            risk_score += 35

    # 3. Repeated incorrect quiz answers
    if int(incorrect_count or 0) >= 3:
        indicators.append(
            {
                "code": "repeated_incorrect_answers",
                "severity": "medium",
                "evidence": f"{int(incorrect_count)} incorrect quiz responses recorded across attempts.",
                "timestamp": quiz_rows[-1]["attempted_at"] if quiz_rows else None,
            }
        )
        risk_score += 20

    # 4. Low lesson completion (avoid penalizing brand-new students with <2 touched lessons)
    if touched >= 2:
        comp_pct = round((completed / touched) * 100.0, 2)
        if comp_pct < cfg["low_completion_percent"]:
            indicators.append(
                {
                    "code": "low_lesson_completion",
                    "severity": "medium",
                    "evidence": f"Completed {completed} of {touched} started lessons ({comp_pct}%).",
                    "timestamp": lp_row["last_progress_at"],
                }
            )
            risk_score += 20

    # 5. Repeated revision requirements
    if revisions >= cfg["high_revision_count"]:
        indicators.append(
            {
                "code": "high_revision_frequency",
                "severity": "low",
                "evidence": f"{revisions} lesson revision cycles recorded.",
                "timestamp": lp_row["last_progress_at"],
            }
        )
        risk_score += 15

    # 6. Sudden reduction in learning activity
    prev_7d = int(act_row["prev_7d"] or 0)
    recent_7d = int(act_row["recent_7d"] or 0)
    if prev_7d >= 4 and recent_7d <= (prev_7d * cfg["activity_drop_ratio"]):
        indicators.append(
            {
                "code": "sudden_activity_drop",
                "severity": "medium",
                "evidence": f"Activity dropped from {prev_7d} events in prior 7 days to {recent_7d} in recent 7 days.",
                "timestamp": act_row["last_event_at"],
            }
        )
        risk_score += 20

    if risk_score >= 50:
        risk_level = "High"
    elif risk_score >= 25:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    return {
        "student_id": student_id,
        "risk_level": risk_level,
        "risk_score": min(100, risk_score),
        "insufficient_data": (touched < 2 and quiz_count < cfg["min_quiz_attempts"] and total_events < 3),
        "needs_support": risk_level in ("Medium", "High"),
        "indicators": indicators,
        "thresholds_used": cfg,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }
