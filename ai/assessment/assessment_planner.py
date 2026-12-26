"""Plans progressive, multi-concept, and misconception-focused assessments."""

from __future__ import annotations

from typing import Any

from ai.profiling.learner_profile import build_learner_profile

VALID_ASSESSMENT_MODES = {
    "progressive",
    "multi_concept",
    "application_based",
    "mastery_check",
    "misconception_focused",
    "revision",
}


def plan_assessment(
    *,
    assessment_mode: str = "progressive",
    lesson_id: str | None = None,
    topic: str | None = None,
    requested_difficulty: str | None = None,
    progress_records: list[dict[str, Any]] | None = None,
    quiz_attempts: list[dict[str, Any]] | None = None,
    question_count: int = 5,
) -> dict[str, Any]:
    """Build an explainable assessment blueprint using actual learner profile data."""

    mode = assessment_mode if assessment_mode in VALID_ASSESSMENT_MODES else "progressive"
    profile = build_learner_profile(progress_records, quiz_attempts)

    weak_topics = [
        tp["topic"] for tp in profile["topic_profiles"] if tp["status"] in {"needs_revision", "developing"}
    ]
    selected_topics = [topic] if (topic and topic.strip()) else (weak_topics[:3] or ["General Class 8"])

    if requested_difficulty in {"easy", "medium", "hard"}:
        difficulty = requested_difficulty
    elif any(tp["status"] == "needs_revision" for tp in profile["topic_profiles"]):
        difficulty = "easy"
    elif any(tp["status"] == "mastered" for tp in profile["topic_profiles"]):
        difficulty = "hard"
    else:
        difficulty = "medium"

    return {
        "assessment_mode": mode,
        "lesson_id": lesson_id,
        "target_topics": selected_topics,
        "difficulty": difficulty,
        "question_count": max(1, min(int(question_count), 10)),
        "focus_reason": "Targeted weak/developing topics from quiz history." if weak_topics else "Standard lesson check.",
    }
