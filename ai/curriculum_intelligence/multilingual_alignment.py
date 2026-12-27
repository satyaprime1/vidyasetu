"""Phase 10 — Multilingual (Telugu & English) Curriculum Alignment Engine."""

from __future__ import annotations

from typing import Any

from ai.quality_engine.multilingual_quality import (
    CURATED_TELUGU_SCIENCE_TERMS,
    evaluate_telugu_english_quality,
)


def verify_bilingual_outcome_alignment(
    *,
    outcome_id: str,
    english_text: str,
    telugu_text: str,
    key_english_terms: list[str] | None = None,
) -> dict[str, Any]:
    """Verify Telugu and English curriculum outcomes preserve terminology and meaning."""
    issues: list[str] = []
    if not english_text.strip() or not telugu_text.strip():
        issues.append("Both English and Telugu texts must be non-empty.")
        return {"outcome_id": outcome_id, "aligned": False, "issues": issues}

    expected_te_terms: list[str] = []
    for en_term in key_english_terms or []:
        te_term = CURATED_TELUGU_SCIENCE_TERMS.get(en_term.strip().lower())
        if te_term:
            expected_te_terms.append(te_term)

    te_eval = evaluate_telugu_english_quality(
        telugu_text,
        expected_language="te",
        expected_terms=expected_te_terms or None,
    )
    if not te_eval["passed"]:
        issues.extend(te_eval["issues"])

    return {
        "outcome_id": outcome_id,
        "aligned": len(issues) == 0,
        "telugu_quality_score": te_eval["quality_score"],
        "verified_telugu_terms": expected_te_terms,
        "issues": issues,
        "fluency_treated_as_correctness": False,
    }


def run_multilingual_curriculum_benchmark() -> dict[str, Any]:
    """Run manually reviewed Telugu-English curriculum alignment benchmark."""
    reviewed_cases = [
        {
            "outcome_id": "LO-1.1",
            "english_text": "Understand electric current as the flow of electric charge in a closed circuit.",
            "telugu_text": "మూసిన వలయంలో విద్యుత్ ఆవేశం ప్రవహించడాన్ని విద్యుత్ ప్రవాహం అంటారు.",
            "key_english_terms": ["electric current", "electric charge"],
            "expected_aligned": True,
        },
        {
            "outcome_id": "LO-1.2",
            "english_text": "Relate voltage and resistance in an electric circuit.",
            "telugu_text": "వలయంలో వోల్టేజ్ మరియు నిరోధం మధ్య సంబంధాన్ని వివరించండి.",
            "key_english_terms": ["voltage", "resistance"],
            "expected_aligned": True,
        },
        {
            "outcome_id": "LO-2.1",
            "english_text": "Explain photosynthesis in green plants.",
            "telugu_text": "మొక్కలలో శ్వాసక్రియ గురించి వివరించండి.",  # Incorrect term (respiration instead of photosynthesis)
            "key_english_terms": ["photosynthesis"],
            "expected_aligned": False,
        },
    ]

    results = []
    correct = 0
    for c in reviewed_cases:
        res = verify_bilingual_outcome_alignment(
            outcome_id=c["outcome_id"],
            english_text=c["english_text"],
            telugu_text=c["telugu_text"],
            key_english_terms=c["key_english_terms"],
        )
        matched = res["aligned"] == c["expected_aligned"]
        if matched:
            correct += 1
        results.append({**res, "expected_aligned": c["expected_aligned"], "benchmark_matched": matched})

    return {
        "total_cases": len(reviewed_cases),
        "benchmark_accuracy": round(correct / len(reviewed_cases), 2),
        "results": results,
    }
