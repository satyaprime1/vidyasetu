"""Diagnostic assessment generator grounded in selected lesson content."""

from __future__ import annotations

from typing import Any

from ai.quiz_generator import parse_practice_questions


def generate_diagnostic_assessment(
    lesson: dict[str, Any],
    *,
    previous_question_ids: set[str] | list[str] | None = None,
    limit: int = 3,
    assessment_mode: bool = True,
) -> dict[str, Any]:
    """Build a short diagnostic assessment from a lesson without repeating prior questions."""

    if not isinstance(lesson, dict) or not lesson.get("id"):
        raise ValueError("Valid lesson dictionary with 'id' is required.")

    seen = {str(qid).strip() for qid in (previous_question_ids or []) if str(qid).strip()}
    raw_quiz = lesson.get("quiz") or []
    if not isinstance(raw_quiz, list) or not raw_quiz:
        return {
            "status": "insufficient_content",
            "lesson_id": lesson["id"],
            "questions": [],
            "source_references": [{"lesson_id": lesson["id"], "title": lesson.get("title")}],
            "message": "No diagnostic questions available in the selected lesson.",
        }

    # Validate full quiz first, then filter out previously asked question IDs
    validated = parse_practice_questions(raw_quiz, assessment_mode=False)
    fresh = [q for q in validated if q["question_id"] not in seen]
    if not fresh:
        fresh = validated

    selected = fresh[: max(1, limit)]
    sanitized = parse_practice_questions(selected, assessment_mode=assessment_mode)

    return {
        "status": "ready",
        "lesson_id": lesson["id"],
        "subject": lesson.get("subject"),
        "questions": sanitized,
        "count": len(sanitized),
        "source_references": [{"lesson_id": lesson["id"], "title": lesson.get("title")}],
        "reason": "Diagnostic check generated from selected lesson fundamentals.",
    }
