"""Objective learning-session analyzer grounded strictly in recorded session events."""

from __future__ import annotations

from typing import Any


def analyze_learning_session(session_data: dict[str, Any] | None) -> dict[str, Any]:
    """Summarize actual session activity without fabricating stats or inferring emotions."""

    data = session_data or {}
    concepts_studied = [str(c).strip() for c in (data.get("concepts_studied") or []) if str(c).strip()]
    questions_asked = [str(q).strip() for q in (data.get("questions_asked") or []) if str(q).strip()]
    topics_revised = [str(t).strip() for t in (data.get("topics_revised") or []) if str(t).strip()]
    lessons_completed = [str(l).strip() for l in (data.get("lessons_completed") or []) if str(l).strip()]
    mistakes = [m for m in (data.get("mistakes") or []) if isinstance(m, dict)]
    quiz_results = [q for q in (data.get("quiz_results") or []) if isinstance(q, dict)]

    topics_covered = sorted(set(concepts_studied + topics_revised))

    understood: list[str] = []
    needs_practice: list[str] = []

    for qr in quiz_results:
        topic = str(qr.get("topic") or "").strip()
        score = qr.get("score")
        total = qr.get("total_questions")
        if topic and isinstance(score, (int, float)) and isinstance(total, (int, float)) and total > 0:
            pct = (float(score) / float(total)) * 100.0
            if pct >= 80.0 and topic not in understood:
                understood.append(topic)
            elif pct < 60.0 and topic not in needs_practice:
                needs_practice.append(topic)

    for m in mistakes:
        topic = str(m.get("topic") or "").strip()
        if topic and topic not in needs_practice:
            needs_practice.append(topic)

    if needs_practice:
        next_activity = f"Revise {needs_practice[0]} and complete a short practice quiz."
    elif topics_covered:
        next_activity = f"Attempt an application quiz on {topics_covered[0]}."
    else:
        next_activity = "Open a downloaded lesson to start studying."

    return {
        "topics_covered": topics_covered,
        "questions_asked_count": len(questions_asked),
        "lessons_completed": lessons_completed,
        "concepts_understood": understood,
        "areas_needing_practice": needs_practice,
        "recommended_revision_topics": needs_practice,
        "suggested_next_activity": next_activity,
    }
