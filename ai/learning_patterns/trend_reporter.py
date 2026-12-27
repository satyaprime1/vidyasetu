"""Longitudinal cohort trend comparator for curriculum improvement."""

from __future__ import annotations

from typing import Any


def compare_cohort_trends(
    baseline_report: dict[str, Any],
    current_report: dict[str, Any],
    *,
    improvement_threshold_pct: float = 5.0,
) -> dict[str, Any]:
    """Compare two privacy-validated cohort pattern reports without claiming causation."""
    if not baseline_report.get("ok") or not current_report.get("ok"):
        return {
            "ok": False,
            "status": "privacy_or_validation_failed",
            "improved_topics": [],
            "persistent_difficulty_topics": [],
            "newly_emerging_gaps": [],
        }

    base_map = {p["topic"]: p for p in baseline_report.get("patterns", [])}
    curr_map = {p["topic"]: p for p in current_report.get("patterns", [])}

    improved: list[dict[str, Any]] = []
    persistent: list[dict[str, Any]] = []
    emerging: list[dict[str, Any]] = []

    for topic, b_pat in base_map.items():
        if topic not in curr_map:
            improved.append({
                "topic": topic,
                "baseline_error_rate_percent": b_pat["error_rate_percent"],
                "current_error_rate_percent": 0.0,
                "note": "Error rate dropped below pattern reporting threshold.",
            })
        else:
            c_pat = curr_map[topic]
            drop = round(b_pat["error_rate_percent"] - c_pat["error_rate_percent"], 1)
            if drop >= improvement_threshold_pct:
                improved.append({
                    "topic": topic,
                    "baseline_error_rate_percent": b_pat["error_rate_percent"],
                    "current_error_rate_percent": c_pat["error_rate_percent"],
                    "error_reduction_percent": drop,
                })
            else:
                persistent.append({
                    "topic": topic,
                    "current_error_rate_percent": c_pat["error_rate_percent"],
                    "common_misconceptions": c_pat.get("common_misconceptions", []),
                })

    for topic, c_pat in curr_map.items():
        if topic not in base_map:
            emerging.append({
                "topic": topic,
                "current_error_rate_percent": c_pat["error_rate_percent"],
                "common_misconceptions": c_pat.get("common_misconceptions", []),
            })

    return {
        "ok": True,
        "status": "trends_compared",
        "baseline_cohort_size": baseline_report.get("cohort_size"),
        "current_cohort_size": current_report.get("cohort_size"),
        "improved_topics": improved,
        "persistent_difficulty_topics": persistent,
        "newly_emerging_gaps": emerging,
        "observational_correlation_only": True,
        "disclaimer": "Cohort trend changes are observational and do not prove causal impact alone.",
    }
