"""Round 4 multi-metric educational response evaluator."""

from __future__ import annotations

from typing import Any

from ai.evaluator import evaluate_ai_response


def evaluate_round4_response(
    *,
    question: str,
    response_payload: dict[str, Any],
    reference_keywords: list[str] | None = None,
    lesson_content: str | None = None,
    expected_personalized: bool = False,
) -> dict[str, Any]:
    """Evaluate Round 4 quality dimensions including reference keywords and personalisation."""

    base = evaluate_ai_response(
        question=question,
        response_payload=response_payload,
        lesson_content=lesson_content,
        expected_keywords=reference_keywords,
    )
    text = str(response_payload.get("response") or "").lower()
    ref_hits = 0
    if reference_keywords:
        ref_hits = sum(1 for kw in reference_keywords if kw.lower() in text)
        ref_score = round(ref_hits / len(reference_keywords), 2)
    else:
        ref_score = 1.0 if base["overall_pass"] else 0.0

    personalized_ok = True
    if expected_personalized:
        personalized_ok = bool(response_payload.get("context_mode") == "lesson_based" or response_payload.get("adapted") is not None)

    return {
        **base,
        "reference_match_ratio": ref_score,
        "personalisation_present": personalized_ok,
        "overall_round4_pass": bool(base["overall_pass"] and ref_score >= 0.5 and personalized_ok),
    }
