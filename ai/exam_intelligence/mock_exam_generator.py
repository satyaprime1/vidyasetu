"""Syllabus-aligned mock exam generator (general and personalized modes)."""

from __future__ import annotations

from typing import Any

from ai.exam_intelligence.exam_blueprint import generate_exam_blueprint
from ai.exam_intelligence.exam_question_selector import select_exam_questions


def generate_mock_exam(
    syllabus_data: dict[str, Any],
    *,
    mode: str = "personalized",
    weak_topics: list[str] | None = None,
    blueprint: dict[str, Any] | None = None,
    total_questions: int = 8,
    question_pool: list[dict[str, Any]] | None = None,
    assessment_mode: bool = True,
) -> dict[str, Any]:
    """Generate a validated mock examination without answer leakage when assessment_mode=True."""
    active_blueprint = blueprint or generate_exam_blueprint(
        syllabus_data,
        total_questions=total_questions,
    )
    raw_questions = select_exam_questions(
        active_blueprint,
        weak_topics=weak_topics,
        mode=mode,
        question_pool=question_pool,
    )

    if assessment_mode:
        questions = [
            {
                "question_id": q["question_id"],
                "topic": q["topic"],
                "question": q["question"],
                "options": q["options"],
                "difficulty": q["difficulty"],
                "cognitive_category": q["cognitive_category"],
                "marks": q["marks"],
            }
            for q in raw_questions
        ]
    else:
        questions = raw_questions

    return {
        "exam_mode": mode,
        "subject": syllabus_data.get("subject", "Science"),
        "assessment_mode": assessment_mode,
        "blueprint": active_blueprint,
        "question_count": len(questions),
        "total_marks": sum(q["marks"] for q in questions),
        "questions": questions,
        "source": "local_exam_bank",
    }
