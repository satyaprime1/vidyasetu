"""Repeatable AI regression detector comparing current metrics against baseline."""

from __future__ import annotations

from typing import Any


def detect_ai_regressions(
    current_metrics: dict[str, Any],
    baseline_metrics: dict[str, Any],
    *,
    tolerance: float = 0.02,
) -> dict[str, Any]:
    """Compare current benchmark metrics against baseline and flag any regressions."""
    regressions: list[str] = []

    for key, base_val in baseline_metrics.items():
        if key not in current_metrics:
            regressions.append(f"Missing metric '{key}' in current run.")
            continue
        curr_val = current_metrics[key]
        if isinstance(base_val, bool):
            if base_val and not bool(curr_val):
                regressions.append(f"Regression in '{key}': expected True, got {curr_val}.")
        elif isinstance(base_val, (int, float)) and isinstance(curr_val, (int, float)):
            if float(curr_val) + tolerance < float(base_val):
                regressions.append(
                    f"Regression in '{key}': {curr_val} < baseline {base_val}."
                )

    return {
        "regression_detected": len(regressions) > 0,
        "regressions": regressions,
        "current_metrics": current_metrics,
        "baseline_metrics": baseline_metrics,
    }
