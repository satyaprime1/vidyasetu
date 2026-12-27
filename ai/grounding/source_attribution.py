"""Lesson grounding, section citation, and unsupported-answer detection."""

from __future__ import annotations

import re
from typing import Any

from ai.relevance_ranker import rank_lesson_matches


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[\w\u0C00-\u0C7F]+", (text or "").lower()) if len(t) >= 3}


def ground_answer_in_lesson(
    *,
    question: str,
    response_text: str,
    lesson: dict[str, Any] | None,
    language: str = "en",
) -> dict[str, Any]:
    """Verify whether response_text is grounded in lesson sections and attach real references."""

    if not lesson or not isinstance(lesson, dict):
        return {
            "grounding_status": "general_knowledge",
            "confidence": "low",
            "source_references": [],
            "uncertainty_notice": "No lesson content was supplied; answer reflects general educational knowledge.",
        }

    ranked = rank_lesson_matches(
        question=question,
        lessons=[lesson],
        language=language,
        subject=lesson.get("subject"),
        lesson_id=lesson.get("id"),
    )
    if not ranked:
        return {
            "grounding_status": "insufficient_content",
            "confidence": "low",
            "source_references": [],
            "uncertainty_notice": (
                "The selected lesson does not contain enough information to answer this question directly."
            ),
        }

    top_snippet = ranked[0]["snippet"]
    overlap = _tokens(response_text) & _tokens(top_snippet)
    refs = [
        {
            "lesson_id": lesson.get("id"),
            "title": lesson.get("title"),
            "score": ranked[0]["score"],
        }
    ]

    if overlap:
        return {
            "grounding_status": "lesson_supported",
            "confidence": "high" if len(overlap) >= 2 else "moderate",
            "source_references": refs,
            "uncertainty_notice": None,
        }

    return {
        "grounding_status": "general_knowledge",
        "confidence": "low",
        "source_references": refs,
        "uncertainty_notice": "Answer goes beyond the retrieved lesson excerpt and should be reviewed.",
    }
