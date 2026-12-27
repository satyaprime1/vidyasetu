"""Rubric & key-concept evaluator for subjective and OCR-extracted handwritten answers."""

from __future__ import annotations

import re
from typing import Any

from ai.trust_engine.consistency_checker import check_marking_consistency
from ai.trust_engine.review_recommender import evaluate_review_need

_STOPWORDS = {
    "the", "is", "are", "was", "were", "a", "an", "of", "in", "to", "for",
    "and", "or", "with", "that", "this", "it", "as", "by", "from", "on", "at",
}


def normalize_student_answer_text(text: str, *, input_mode: str = "text") -> str:
    """Clean extra whitespace and common OCR line-break artifacts."""
    cleaned = re.sub(r"-\s*\n\s*", "", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if input_mode == "ocr_text":
        cleaned = cleaned.replace("|", "l")
    return cleaned


def _extract_reference_concepts(reference_answer: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9_]+", reference_answer.lower())
    seen: set[str] = set()
    concepts: list[str] = []
    for tok in tokens:
        if len(tok) >= 4 and tok not in _STOPWORDS and tok not in seen:
            seen.add(tok)
            concepts.append(tok)
    return concepts[:8]


def evaluate_subjective_answer(
    *,
    question: str,
    student_answer: str | None,
    reference_answer: str = "",
    key_concepts: list[str] | None = None,
    alternative_answers: list[str] | None = None,
    expected_numeric: float | None = None,
    numeric_tolerance: float = 0.05,
    required_steps: list[str] | None = None,
    max_marks: float = 2.0,
    input_mode: str = "text",
    ocr_confidence: float | None = None,
) -> dict[str, Any]:
    """Evaluate a descriptive, numeric, or OCR-extracted answer with consistency & review checks."""
    if input_mode == "image" and not (student_answer and student_answer.strip()):
        review = evaluate_review_need(
            question=question,
            student_answer=student_answer,
            proposed_evaluation={"marks_awarded": 0.0, "max_marks": max_marks},
            confidence=0.0,
            input_mode=input_mode,
        )
        return {
            "status": "ocr_required",
            "input_mode": input_mode,
            "marks_awarded": 0.0,
            "max_marks": max_marks,
            "human_review": review,
            "feedback": "Raw image OCR requires an external OCR/vision service. Provide extracted text with input_mode='ocr_text'.",
            "disclaimer": "Automated practice marking only; not equivalent to official teacher evaluation.",
        }

    if not student_answer or not student_answer.strip():
        return {
            "status": "empty_answer",
            "input_mode": input_mode,
            "marks_awarded": 0.0,
            "max_marks": max_marks,
            "concept_coverage": 0.0,
            "matched_concepts": [],
            "missing_concepts": list(key_concepts or []),
            "missing_steps": list(required_steps or []),
            "feedback": "No answer was submitted.",
            "disclaimer": "Automated practice marking only; not equivalent to official teacher evaluation.",
        }

    cleaned = normalize_student_answer_text(student_answer, input_mode=input_mode)
    lower_ans = cleaned.lower()

    # Alternative exact/synonym answer recognition
    for alt in alternative_answers or []:
        if alt.strip() and alt.strip().lower() in lower_ans:
            review = evaluate_review_need(
                question=question,
                student_answer=cleaned,
                proposed_evaluation={"marks_awarded": float(max_marks), "max_marks": float(max_marks)},
                confidence=0.90 if ocr_confidence is None else ocr_confidence,
                input_mode=input_mode,
                ocr_confidence=ocr_confidence,
                multiple_valid_answers=True,
            )
            return {
                "status": "evaluated",
                "question": question,
                "input_mode": input_mode,
                "marks_awarded": float(max_marks),
                "max_marks": float(max_marks),
                "concept_coverage": 1.0,
                "matched_concepts": [alt.strip()],
                "missing_concepts": [],
                "missing_steps": [],
                "consistency_check": {"consistent": True, "issues": []},
                "human_review": review,
                "feedback": "Strong answer matching an accepted alternative response.",
                "source": "local_rubric_evaluator",
                "disclaimer": "Automated practice marking only; not equivalent to official teacher evaluation.",
            }

    # Numeric/mathematical equivalence check
    numeric_matched = False
    if expected_numeric is not None:
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", lower_ans)]
        numeric_matched = any(abs(n - expected_numeric) <= numeric_tolerance for n in nums)

    expected_concepts = [c.strip() for c in (key_concepts or []) if c and c.strip()]
    if not expected_concepts and reference_answer.strip():
        expected_concepts = _extract_reference_concepts(reference_answer)

    if not expected_concepts and expected_numeric is None:
        review = evaluate_review_need(
            question=question,
            student_answer=cleaned,
            proposed_evaluation={"marks_awarded": None, "max_marks": max_marks},
            confidence=0.2,
            input_mode=input_mode,
            rubric_ambiguous=True,
        )
        return {
            "status": "no_rubric",
            "input_mode": input_mode,
            "marks_awarded": None,
            "max_marks": max_marks,
            "human_review": review,
            "feedback": "Reference answer or key concepts are required for automated evaluation.",
            "disclaimer": "Automated practice marking only; not equivalent to official teacher evaluation.",
        }

    matched: list[str] = []
    missing: list[str] = []
    for concept in expected_concepts:
        c_lower = concept.lower()
        if c_lower in lower_ans:
            matched.append(concept)
        else:
            c_words = [w for w in re.findall(r"[a-zA-Z0-9]+", c_lower) if w not in _STOPWORDS]
            if c_words and all(w in lower_ans for w in c_words):
                matched.append(concept)
            else:
                missing.append(concept)

    missing_steps = [
        step for step in (required_steps or [])
        if step.strip().lower() not in lower_ans
    ]

    if expected_concepts:
        coverage = len(matched) / len(expected_concepts)
        if expected_numeric is not None:
            coverage = 0.5 * coverage + 0.5 * (1.0 if numeric_matched else 0.0)
    else:
        coverage = 1.0 if numeric_matched else 0.0

    raw_marks = coverage * float(max_marks)
    awarded = max(0.0, min(float(max_marks), round(raw_marks * 2.0) / 2.0))

    if coverage >= 0.85:
        feedback = "Strong answer covering the core concepts clearly."
    elif coverage >= 0.5:
        feedback = f"Partially correct. Include missing concept(s): {', '.join(missing) or 'expected value'}."
    else:
        feedback = f"Needs improvement. Review and mention: {', '.join(missing) or 'expected value'}."

    consistency = check_marking_consistency(
        marks_awarded=awarded,
        max_marks=float(max_marks),
        explanation=feedback,
        concept_coverage=coverage,
    )
    eval_conf = 0.85 if coverage >= 0.7 else (0.60 if coverage >= 0.4 else 0.45)
    if ocr_confidence is not None:
        eval_conf = min(eval_conf, ocr_confidence)
    if not consistency["consistent"]:
        eval_conf = min(eval_conf, 0.35)

    review = evaluate_review_need(
        question=question,
        student_answer=cleaned,
        proposed_evaluation={"marks_awarded": awarded, "max_marks": float(max_marks)},
        confidence=eval_conf,
        input_mode=input_mode,
        ocr_confidence=ocr_confidence,
        stages_disagree=not consistency["consistent"],
    )

    return {
        "status": "evaluated",
        "question": question,
        "input_mode": input_mode,
        "marks_awarded": awarded,
        "max_marks": float(max_marks),
        "concept_coverage": round(coverage, 3),
        "numeric_matched": numeric_matched if expected_numeric is not None else None,
        "matched_concepts": matched,
        "missing_concepts": missing,
        "missing_steps": missing_steps,
        "consistency_check": consistency,
        "human_review": review,
        "feedback": feedback,
        "source": "local_rubric_evaluator",
        "disclaimer": "Automated practice marking only; not equivalent to official teacher evaluation.",
    }
