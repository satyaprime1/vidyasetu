"""Human-in-the-loop review escalation for uncertain or conflicting AI results."""

from __future__ import annotations

from typing import Any


def evaluate_review_need(
    *,
    question: str,
    student_answer: str | None,
    proposed_evaluation: dict[str, Any],
    confidence: float,
    input_mode: str = "text",
    ocr_confidence: float | None = None,
    rubric_ambiguous: bool = False,
    multiple_valid_answers: bool = False,
    sources_conflicting: bool = False,
    stages_disagree: bool = False,
    insufficient_evidence: bool = False,
) -> dict[str, Any]:
    """Decide whether human review is required and build a structured review record."""
    reasons: list[str] = []
    issue_code = "none"

    if input_mode == "image" and not (student_answer and student_answer.strip()):
        reasons.append("Answer image requires external OCR before evaluation.")
        issue_code = "unclear_image_or_ocr_required"
    if ocr_confidence is not None and ocr_confidence < 0.70:
        reasons.append(f"OCR extraction confidence is low ({round(ocr_confidence, 2)}).")
        issue_code = "low_ocr_confidence"
    if rubric_ambiguous:
        reasons.append("Marking rubric is ambiguous or missing key concepts.")
        issue_code = "ambiguous_rubric"
    if multiple_valid_answers:
        reasons.append("Multiple valid answers or interpretations are possible.")
        issue_code = "multiple_valid_answers"
    if sources_conflicting:
        reasons.append("Retrieved lesson sources contain conflicting statements.")
        issue_code = "conflicting_sources"
    if stages_disagree:
        reasons.append("Automated evaluation and consistency verification stages disagree.")
        issue_code = "evaluation_stage_disagreement"
    if insufficient_evidence:
        reasons.append("Available lesson or assessment evidence is insufficient.")
        issue_code = "insufficient_evidence"
    if confidence < 0.55:
        reasons.append(f"Evaluation confidence ({round(confidence, 2)}) is below approval threshold (0.55).")
        if issue_code == "none":
            issue_code = "low_confidence"

    needs_review = len(reasons) > 0
    return {
        "needs_human_review": needs_review,
        "review_record": {
            "original_question": question,
            "student_answer": student_answer or "",
            "proposed_evaluation": proposed_evaluation,
            "awarded_marks": proposed_evaluation.get("marks_awarded"),
            "max_marks": proposed_evaluation.get("max_marks"),
            "confidence": round(confidence, 3),
            "uncertainty": round(1.0 - confidence, 3),
            "identified_issue": issue_code,
            "reason_for_review": "; ".join(reasons) if reasons else "Approved automatically.",
        } if needs_review else None,
    }
