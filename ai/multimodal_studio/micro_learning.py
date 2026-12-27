"""Interactive micro-learning activities reusing existing assessment evaluator."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer


def generate_micro_activity(
    *,
    concept: str,
    transformed_lesson: dict[str, Any],
    activity_type: str = "predict_outcome",
    difficulty: str = "medium",
) -> dict[str, Any]:
    """Build a structured micro-learning activity grounded in transformed_lesson."""
    simplified = transformed_lesson.get("simplified_explanation") or ""
    terms = transformed_lesson.get("key_terminology") or []
    step_guide = transformed_lesson.get("step_by_step_guide") or []

    if activity_type == "match_terms" and terms:
        instructions = f"Explain the meaning of '{terms[0]['term_en']}' ({terms[0]['term_te']}) in your own words."
        key_concepts = [terms[0]["term_en"].lower()]
    elif activity_type == "explore_variable_change":
        instructions = f"If one variable in {concept} increases while others stay constant, what changes and why?"
        key_concepts = [w for w in concept.lower().split() if len(w) >= 3] + ["increase", "decrease"]
    elif activity_type == "arrange_steps" and len(step_guide) >= 2:
        instructions = f"Describe the first two steps to understand {concept}."
        key_concepts = [w for w in concept.lower().split() if len(w) >= 3]
    else:
        activity_type = "predict_outcome"
        instructions = f"Based on the lesson, what happens when {concept} is applied or changed?"
        key_concepts = [w for w in concept.lower().split() if len(w) >= 3] or [concept.lower()]

    return {
        "activity_type": activity_type,
        "concept": concept,
        "learning_objective": f"Apply understanding of {concept} from the lesson.",
        "instructions": instructions,
        "validation_criteria": {"key_concepts": key_concepts},
        "explanation": simplified,
        "difficulty": difficulty,
    }


def evaluate_micro_activity(
    activity: dict[str, Any],
    student_response: str,
) -> dict[str, Any]:
    """Score a micro-learning activity using the existing subjective evaluator."""
    criteria = activity.get("validation_criteria") or {}
    return evaluate_subjective_answer(
        question=activity.get("instructions", ""),
        student_answer=student_response,
        key_concepts=criteria.get("key_concepts") or [activity.get("concept", "")],
        max_marks=2.0,
    )
