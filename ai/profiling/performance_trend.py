"""Performance trend analyzer across ordered student quiz attempts."""

from __future__ import annotations

from typing import Any


def compute_performance_trend(scores: list[float]) -> dict[str, Any]:
    """Determine whether performance is improving, declining, stable, or insufficient_data."""

    if len(scores) < 2:
        return {
            "trend": "insufficient_data",
            "delta_percent": 0.0,
            "attempts": len(scores),
            "reason": "At least 2 attempts are required to determine a trend.",
        }

    delta = round(float(scores[-1]) - float(scores[0]), 1)
    if delta >= 15.0:
        trend = "improving"
        reason = f"Latest score improved by +{delta} percentage points."
    elif delta <= -15.0:
        trend = "declining"
        reason = f"Latest score dropped by {delta} percentage points."
    else:
        trend = "stable"
        reason = f"Scores remained within {delta:+.1f} percentage points across {len(scores)} attempts."

    return {
        "trend": trend,
        "delta_percent": delta,
        "attempts": len(scores),
        "reason": reason,
    }
