"""Explainable learner knowledge profile builder from real activity records."""

from __future__ import annotations

from typing import Any

from ai.profiling.evidence_analyzer import assess_evidence_confidence
from ai.profiling.performance_trend import compute_performance_trend
from ai.profiling.topic_mastery_analyzer import analyze_topic_mastery


def build_learner_profile(
    progress_records: list[dict[str, Any]] | None = None,
    quiz_attempts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build topic-level knowledge profiles and overall progress summary."""

    progress = progress_records or []
    attempts = quiz_attempts or []
    mastery_map = analyze_topic_mastery(attempts)

    # Collect per-topic score series for trends
    topic_scores: dict[str, list[float]] = {}
    for att in attempts:
        if not isinstance(att, dict):
            continue
        topic = str(att.get("topic") or att.get("lesson_id") or "").strip()
        score = att.get("score")
        total = att.get("total_questions")
        if topic and isinstance(score, (int, float)) and isinstance(total, (int, float)) and total > 0:
            topic_scores.setdefault(topic, []).append((float(score) / float(total)) * 100.0)

    topic_profiles: list[dict[str, Any]] = []
    for topic, info in sorted(mastery_map.items()):
        trend_info = compute_performance_trend(topic_scores.get(topic, []))
        status = info["status"]
        if status == "needs_revision":
            action = f"Revise {topic} and practice 5 easy questions."
        elif status == "mastered":
            action = f"Move to the next topic or try a challenging application question on {topic}."
        elif status == "developing":
            action = f"Practice medium-level questions on {topic}."
        else:
            action = f"Complete at least 2 quiz attempts on {topic} to build a reliable profile."

        effective_status = (
            "improving" if trend_info["trend"] == "improving" and status == "developing" else status
        )
        ev = assess_evidence_confidence(info["attempts"], info["misses"])
        topic_profiles.append(
            {
                "topic": topic,
                "status": effective_status,
                "evidence": info["evidence"],
                "confidence": ev["confidence"],
                "trend": trend_info["trend"],
                "recommended_action": action,
                "accuracy_percent": info["accuracy_percent"],
                "attempts": info["attempts"],
                "related_lesson": info["lesson_id"],
            }
        )

    completed_lessons = [
        str(r.get("lesson_id"))
        for r in progress
        if isinstance(r, dict) and r.get("lesson_id") and str(r.get("status") or "").lower() == "completed"
    ]
    incomplete_lessons = [
        str(r.get("lesson_id"))
        for r in progress
        if isinstance(r, dict) and r.get("lesson_id") and str(r.get("status") or "").lower() != "completed"
    ]

    all_scores = [s for scores in topic_scores.values() for s in scores]
    if len(all_scores) < 2:
        learning_consistency = "insufficient_data"
    elif (max(all_scores) - min(all_scores)) <= 20.0:
        learning_consistency = "consistent"
    else:
        learning_consistency = "variable"

    return {
        "topic_profiles": topic_profiles,
        "completed_lessons": completed_lessons,
        "incomplete_lessons": incomplete_lessons,
        "total_quiz_attempts": len(attempts),
        "learning_consistency": learning_consistency,
    }
