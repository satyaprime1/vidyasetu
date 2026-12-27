"""Teach-Back Intelligence evaluating independent student explanations."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer


def evaluate_teach_back(
    *,
    topic: str,
    expected_concepts: list[str],
    student_explanation: str | None,
    language: str = "en",
) -> dict[str, Any]:
    """Assess whether a student can teach back a concept without confusing fluency for mastery."""
    if not student_explanation or not student_explanation.strip():
        return {
            "status": "insufficient_evidence",
            "understanding_level": "insufficient_evidence",
            "missing_concepts": list(expected_concepts),
            "corrective_feedback": f"Please explain {topic} in your own words to check understanding.",
            "recommended_activity": "review_simplified_explanation",
        }

    eval_res = evaluate_subjective_answer(
        question=f"Teach back the concept of {topic} in your own words.",
        student_answer=student_explanation,
        key_concepts=expected_concepts,
        max_marks=5.0,
    )
    coverage = float(eval_res.get("concept_coverage") or 0.0)
    missing = eval_res.get("missing_concepts", [])
    lower = student_explanation.lower()
    used_example = any(kw in lower for kw in ("example", "for instance", "like a", "such as", "ఉదాహరణ"))

    if coverage >= 0.80:
        level = "strong"
        rec = "try_what_if_challenge"
    elif coverage >= 0.45:
        level = "partial"
        rec = "review_missing_concepts_and_retry"
    else:
        level = "needs_relearning"
        rec = "step_by_step_guided_lesson"

    is_te = language.lower() == "te"
    if missing:
        follow_ups = [
            (f"{topic} లో '{m}' పాత్ర ఏమిటి?" if is_te else f"What role does '{m}' play in {topic}?")
            for m in missing[:2]
        ]
    else:
        follow_ups = [
            (
                f"{topic} ను మీరు బాగా వివరించారు! దీన్ని ఒక కొత్త సమస్యకు అన్వయించగలరా?"
                if is_te
                else f"Great explanation of {topic}! Can you apply it to a new problem?"
            )
        ]

    return {
        "status": "evaluated",
        "topic": topic,
        "language": language,
        "understanding_level": level,
        "concept_coverage": coverage,
        "matched_concepts": eval_res.get("matched_concepts", []),
        "missing_concepts": missing,
        "used_relevant_example": used_example,
        "corrective_feedback": eval_res.get("feedback"),
        "follow_up_questions": follow_ups,
        "recommended_activity": rec,
    }
