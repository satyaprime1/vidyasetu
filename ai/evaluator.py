"""AI response quality evaluation framework for VidyaSetu.

Note: Automated checks evaluate structure, relevance, language consistency,
and completeness. They do NOT guarantee factual truth; human review is
required for verifying textbook factual accuracy.
"""

from __future__ import annotations

import re
from typing import Any

from ai.language_handler import check_output_language_consistency
from ai.response_validator import validate_ai_response_payload

REPRESENTATIVE_BENCHMARK_QUESTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "BM-01",
        "question": "కిరణజన్య సంయోగక్రియ అంటే ఏమిటి?",
        "language": "te",
        "subject": "Science",
        "expected_keywords": ["కిరణజన్య", "మొక్క", "ఆహారం"],
    },
    {
        "id": "BM-02",
        "question": "What is the difference between a plant cell and an animal cell?",
        "language": "en",
        "subject": "Science",
        "expected_keywords": ["cell", "plant", "animal"],
    },
    {
        "id": "BM-03",
        "question": "Solve linear equation 2x + 4 = 10 step by step",
        "language": "en",
        "subject": "Mathematics",
        "expected_keywords": ["x", "step", "3"],
    },
    {
        "id": "BM-04",
        "question": "ఘర్షణ (friction) అంటే ఏమిటి? Explain with example",
        "language": "bilingual",
        "subject": "Science",
        "expected_keywords": ["ఘర్షణ", "friction"],
    },
)


def _tokens(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[\w\u0C00-\u0C7F]+", (text or "").lower()) if len(tok) >= 2}


def evaluate_ai_response(
    *,
    question: str,
    response_payload: dict[str, Any],
    lesson_content: str | None = None,
    expected_keywords: list[str] | None = None,
) -> dict[str, Any]:
    """Evaluate quality dimensions of an AIResponse payload."""

    structural_ok = True
    structural_error: str | None = None
    try:
        validate_ai_response_payload(response_payload)
    except ValueError as exc:
        structural_ok = False
        structural_error = str(exc)

    response_text = str(response_payload.get("response") or "").strip()
    language = str(response_payload.get("language") or "te")

    if not response_payload.get("success"):
        return {
            "overall_pass": False,
            "structurally_correct": structural_ok,
            "structural_error": structural_error,
            "language_consistent": False,
            "language_reason": "request_failed",
            "relevant_to_question": False,
            "relevant_to_lesson": False,
            "complete": False,
            "age_appropriate": False,
            "unsupported_claims_risk": "not_applicable",
            "needs_human_review": True,
            "factual_truth_guaranteed": False,
        }

    lang_ok, lang_reason = check_output_language_consistency(response_text, language)

    q_toks = _tokens(question)
    r_toks = _tokens(response_text)
    kw_hits = True
    if expected_keywords:
        lowered = response_text.lower()
        kw_hits = any(kw.lower() in lowered for kw in expected_keywords)
    relevant_to_question = bool(q_toks & r_toks) or kw_hits

    if lesson_content and lesson_content.strip():
        l_toks = _tokens(lesson_content)
        relevant_to_lesson = bool(l_toks & r_toks)
        unsupported_risk = "low" if relevant_to_lesson else "review_recommended"
    else:
        relevant_to_lesson = True
        unsupported_risk = "unverified_general"

    complete = len(response_text) >= 20
    # Simple readability heuristic for middle-school students: avoid huge unbroken walls of text
    words = response_text.split()
    avg_word_len = (sum(len(w) for w in words) / len(words)) if words else 0.0
    age_appropriate = complete and avg_word_len <= 14.0

    overall_pass = all(
        [
            structural_ok,
            lang_ok,
            relevant_to_question,
            relevant_to_lesson,
            complete,
            age_appropriate,
        ]
    )

    return {
        "overall_pass": overall_pass,
        "structurally_correct": structural_ok,
        "structural_error": structural_error,
        "language_consistent": lang_ok,
        "language_reason": lang_reason,
        "relevant_to_question": relevant_to_question,
        "relevant_to_lesson": relevant_to_lesson,
        "complete": complete,
        "age_appropriate": age_appropriate,
        "unsupported_claims_risk": unsupported_risk,
        "needs_human_review": True,
        "factual_truth_guaranteed": False,
    }
