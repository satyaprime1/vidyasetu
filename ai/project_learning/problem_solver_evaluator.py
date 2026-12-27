"""Practical problem-solving evaluator for student project reasoning."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer


def evaluate_project_reasoning(
    *,
    project_title: str,
    expected_concepts: list[str],
    student_reasoning: str | None,
    observed_result: str | None = None,
    troubleshooting_notes: str | None = None,
) -> dict[str, Any]:
    """Evaluate student project reasoning using transparent rubrics."""
    combined = " ".join(
        part.strip()
        for part in (student_reasoning or "", observed_result or "", troubleshooting_notes or "")
        if part and part.strip()
    )

    if len(combined.split()) < 4:
        return {
            "status": "insufficient_evidence",
            "approved": False,
            "score": None,
            "follow_up_prompt": (
                f"Please describe what you observed in '{project_title}', how you tested it, "
                "and which science concept explains the result."
            ),
            "strengths": [],
            "missing_concepts": list(expected_concepts),
        }

    eval_res = evaluate_subjective_answer(
        question=f"Explain your implementation, testing, and results for {project_title}.",
        student_answer=combined,
        key_concepts=expected_concepts,
        max_marks=5.0,
    )

    coverage = float(eval_res.get("concept_coverage") or 0.0)
    strengths = [f"Correctly applied concept: {c}" for c in eval_res.get("matched_concepts", [])]
    if observed_result and observed_result.strip():
        strengths.append("Recorded actual experimental observations.")
    if troubleshooting_notes and troubleshooting_notes.strip():
        strengths.append("Demonstrated practical troubleshooting reasoning.")

    return {
        "status": "evaluated",
        "approved": coverage >= 0.50,
        "score": eval_res.get("marks_awarded"),
        "max_score": 5.0,
        "concept_coverage": coverage,
        "strengths": strengths,
        "missing_concepts": eval_res.get("missing_concepts", []),
        "learning_objectives_achieved": eval_res.get("matched_concepts", []),
        "improvement_suggestions": eval_res.get("feedback"),
    }
