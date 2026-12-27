"""Rubric & key-concept evaluator for subjective and OCR-extracted handwritten answers."""

from __future__ import annotations

import re
from typing import Any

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
    max_marks: float = 2.0,
    input_mode: str = "text",
) -> dict[str, Any]:
    """Evaluate a descriptive or OCR-extracted handwritten answer against key concepts."""
    if input_mode == "image" and not (student_answer and student_answer.strip()):
        return {
            "status": "ocr_required",
            "input_mode": input_mode,
            "marks_awarded": 0.0,
            "max_marks": max_marks,
            "feedback": "Raw image OCR requires an external OCR/vision service. Provide extracted text with input_mode='ocr_text'.",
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
            "feedback": "No answer was submitted.",
        }

    cleaned = normalize_student_answer_text(student_answer, input_mode=input_mode)
    lower_ans = cleaned.lower()

    expected_concepts = [c.strip() for c in (key_concepts or []) if c and c.strip()]
    if not expected_concepts and reference_answer.strip():
        expected_concepts = _extract_reference_concepts(reference_answer)

    if not expected_concepts:
        return {
            "status": "no_rubric",
            "input_mode": input_mode,
            "marks_awarded": None,
            "max_marks": max_marks,
            "feedback": "Reference answer or key concepts are required for automated evaluation.",
        }

    matched: list[str] = []
    missing: list[str] = []
    for concept in expected_concepts:
        c_lower = concept.lower()
        # Match whole phrase or majority of its content words
        if c_lower in lower_ans:
            matched.append(concept)
        else:
            c_words = [w for w in re.findall(r"[a-zA-Z0-9]+", c_lower) if w not in _STOPWORDS]
            if c_words and all(w in lower_ans for w in c_words):
                matched.append(concept)
            else:
                missing.append(concept)

    coverage = len(matched) / len(expected_concepts)
    # Round partial credit to nearest 0.5
    raw_marks = coverage * float(max_marks)
    awarded = round(raw_marks * 2.0) / 2.0
    awarded = max(0.0, min(float(max_marks), awarded))

    if coverage >= 0.85:
        feedback = "Strong answer covering the core concepts clearly."
    elif coverage >= 0.5:
        feedback = f"Partially correct. Include missing concept(s): {', '.join(missing)}."
    else:
        feedback = f"Needs improvement. Review and mention: {', '.join(missing)}."

    return {
        "status": "evaluated",
        "question": question,
        "input_mode": input_mode,
        "marks_awarded": awarded,
        "max_marks": float(max_marks),
        "concept_coverage": round(coverage, 3),
        "matched_concepts": matched,
        "missing_concepts": missing,
        "feedback": feedback,
        "source": "local_rubric_evaluator",
    }
