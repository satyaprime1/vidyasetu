"""AI Learning Intervention Evaluator comparing initial vs reassessment outcomes."""

from __future__ import annotations

from typing import Any

from ai.learning_intelligence.learning_evaluator import measure_learning_improvement


def evaluate_intervention(
    *,
    topic: str,
    strategy_used: str,
    initial_score: int,
    initial_total: int,
    final_score: int,
    final_total: int,
    corrected_misconceptions: list[str] | None = None,
) -> dict[str, Any]:
    """Evaluate whether a teaching intervention was followed by measurable improvement."""

    measurement = measure_learning_improvement(
        topic=topic,
        pre_score=initial_score,
        pre_total=initial_total,
        post_score=final_score,
        post_total=final_total,
        pre_attempts=1,
        post_attempts=2,
        corrected_misconceptions=corrected_misconceptions,
    )
    effectiveness = (
        "positive_change_observed"
        if measurement["improved"]
        else ("no_change_observed" if measurement["observed_delta_percent"] == 0 else "decline_observed")
    )
    return {
        **measurement,
        "strategy_used": strategy_used,
        "intervention_outcome": effectiveness,
    }
