"""Feature 4 — AI Model Drift and Regression Monitor."""

from __future__ import annotations

from typing import Any

from ai.quality_engine.multilingual_quality import evaluate_telugu_english_quality
from ai.quality_engine.regression_evaluator import detect_ai_regressions


def evaluate_model_drift_and_regression(
    *,
    benchmark_cases: list[dict[str, Any]],
    baseline_metrics: dict[str, Any],
    model_version: str = "local-v1",
    prompt_version: str = "v1",
    max_latency_ms: float = 500.0,
) -> dict[str, Any]:
    """Evaluate benchmark outputs against reviewed references and baseline metrics."""
    if not benchmark_cases:
        raise ValueError("benchmark_cases must be non-empty.")

    total = len(benchmark_cases)
    factual_hits = 0
    structured_hits = 0
    telugu_scores: list[float] = []
    latencies: list[float] = []
    total_tokens = 0
    case_warnings: list[dict[str, Any]] = []

    for idx, case in enumerate(benchmark_cases):
        if not isinstance(case, dict):
            continue
        cid = str(case.get("case_id") or f"case-{idx + 1}")
        output_text = str(case.get("output_text") or "").strip()
        expected_terms = [str(t).lower() for t in (case.get("expected_key_terms") or [])]
        structured_ok = bool(case.get("structured_valid", True))
        lang = str(case.get("language") or "en").lower()
        lat = float(case.get("latency_ms") or 0.0)
        tokens = int(case.get("tokens_used") or 0)

        latencies.append(lat)
        total_tokens += tokens
        if structured_ok:
            structured_hits += 1
        else:
            case_warnings.append({"case_id": cid, "issue": "structured_response_failure"})

        # Factual & numeric check: key reference terms and source numbers must appear accurately
        lower_out = output_text.lower()
        source_nums = [str(n) for n in (case.get("source_numbers") or [])]
        num_ok = all(num in output_text for num in source_nums) if source_nums else True
        if not num_ok:
            case_warnings.append({"case_id": cid, "issue": "numeric_value_mismatch"})

        if expected_terms:
            matched = sum(1 for t in expected_terms if t in lower_out)
            if (matched / len(expected_terms)) >= 0.7 and num_ok:
                factual_hits += 1
            else:
                case_warnings.append({"case_id": cid, "issue": "factual_key_term_degradation"})
        elif output_text and num_ok:
            factual_hits += 1

        if lang == "te":
            te_eval = evaluate_telugu_english_quality(
                output_text,
                expected_language="te",
                expected_terms=case.get("expected_telugu_terms"),
            )
            telugu_scores.append(float(te_eval["quality_score"]))
            if not te_eval["passed"]:
                case_warnings.append({"case_id": cid, "issue": "telugu_quality_regression", "details": te_eval["issues"]})

        if lat > max_latency_ms:
            case_warnings.append({"case_id": cid, "issue": "latency_threshold_exceeded", "latency_ms": lat})

    avg_latency = round(sum(latencies) / max(1, len(latencies)), 3)
    current_metrics = {
        "factual_accuracy": round(factual_hits / total, 3),
        "structured_validity_rate": round(structured_hits / total, 3),
        "telugu_quality_score": round(sum(telugu_scores) / len(telugu_scores), 3) if telugu_scores else 1.0,
        "retrieval_relevance": round(
            sum(float(c.get("retrieval_relevance", 1.0)) for c in benchmark_cases) / total, 3
        ),
        "marking_consistency": round(
            sum(float(c.get("marking_consistency", 1.0)) for c in benchmark_cases) / total, 3
        ),
    }

    reg = detect_ai_regressions(current_metrics, baseline_metrics, tolerance=0.02)
    regressions = list(reg["regressions"])
    if avg_latency > max_latency_ms:
        regressions.append(f"Latency regression: avg {avg_latency} ms > max {max_latency_ms} ms.")

    return {
        "model_version": model_version,
        "prompt_version": prompt_version,
        "regression_detected": len(regressions) > 0,
        "regressions": regressions,
        "case_warnings": case_warnings,
        "current_metrics": current_metrics,
        "baseline_metrics": baseline_metrics,
        "avg_latency_ms": avg_latency,
        "total_tokens": total_tokens,
        "length_bias_ignored": True,
    }
