"""Interpretable mathematical forgetting models for retention estimation."""

from __future__ import annotations

import math
from typing import Any

DIFFICULTY_MODIFIERS = {
    "easy": 1.20,
    "medium": 1.00,
    "hard": 0.78,
}


def baseline_exponential_decay(days_elapsed: float, half_life_days: float = 7.0) -> float:
    """Simple time-only exponential forgetting baseline."""
    t = max(0.0, float(days_elapsed))
    h = max(0.5, float(half_life_days))
    retention = math.exp(-math.log(2.0) * t / h)
    return round(max(0.0, min(1.0, retention)), 4)


def adjusted_retention_probability(
    *,
    days_elapsed: float,
    initial_accuracy: float,
    successful_revisions: int = 0,
    repeated_mistakes: int = 0,
    difficulty: str = "medium",
) -> dict[str, Any]:
    """Estimate retention using an SM-2-inspired stability and exponential decay model."""
    t = max(0.0, float(days_elapsed))
    acc = max(0.0, min(1.0, float(initial_accuracy)))
    revs = max(0, int(successful_revisions))
    mistakes = max(0, int(repeated_mistakes))
    diff_key = str(difficulty or "medium").lower()
    diff_mod = DIFFICULTY_MODIFIERS.get(diff_key, 1.0)

    # Base stability in days (1.5 to 6.5 days depending on initial accuracy)
    base_stability = (1.5 + 5.0 * acc) * diff_mod
    # Each successful revision compounds stability; repeated mistakes dampen the ease factor.
    ease_factor = max(1.25, 2.1 - 0.15 * min(mistakes, 5))
    stability_days = max(1.0, base_stability * (ease_factor ** revs))

    # Decay rate slows as stability grows.
    retention = math.exp(-t / stability_days)
    retention = max(0.01, min(0.99, retention))
    forgetting_risk = 1.0 - retention

    return {
        "model_type": "adjusted_sm2_decay",
        "retention_probability": round(retention, 4),
        "forgetting_risk": round(forgetting_risk, 4),
        "memory_stability_days": round(stability_days, 2),
        "days_elapsed": round(t, 2),
    }
