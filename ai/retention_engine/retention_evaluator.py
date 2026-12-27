"""Long-term learning outcome evaluation across initial, immediate, and delayed stages."""

from __future__ import annotations

from typing import Any

from ai.learning_intelligence.learning_evaluator import measure_learning_improvement


def evaluate_long_term_retention(
    *,
    topic: str,
    initial_score: int,
    initial_total: int,
    immediate_score: int | None = None,
    immediate_total: int | None = None,
    delayed_score: int | None = None,
    delayed_total: int | None = None,
    days_between_immediate_and_delayed: float | None = None,
    corrected_misconceptions: list[str] | None = None,
) -> dict[str, Any]:
    """Evaluate retention across Initial -> Immediate -> Delayed reassessment stages."""
    init_acc = (initial_score / initial_total * 100.0) if initial_total > 0 else 0.0

    imm_acc: float | None = None
    if immediate_score is not None and immediate_total:
        imm_acc = immediate_score / immediate_total * 100.0

    del_acc: float | None = None
    if delayed_score is not None and delayed_total:
        del_acc = delayed_score / delayed_total * 100.0

    base_eval = None
    if immediate_score is not None and immediate_total:
        base_eval = measure_learning_improvement(
            topic=topic,
            pre_score=initial_score,
            pre_total=initial_total,
            post_score=delayed_score if del_acc is not None else immediate_score,
            post_total=delayed_total if del_acc is not None else immediate_total,
            corrected_misconceptions=corrected_misconceptions,
        )

    if del_acc is None or imm_acc is None:
        outcome = "insufficient_stages"
        retention_gain = None
        post_revision_decay = None
        summary = "Immediate and delayed reassessment scores are both required for long-term retention evaluation."
    else:
        retention_gain = round(del_acc - init_acc, 1)
        post_revision_decay = round(imm_acc - del_acc, 1)
        if del_acc >= 75.0 and post_revision_decay <= 15.0:
            outcome = "sustained_mastery"
            summary = f"{topic} retained strongly ({round(del_acc, 1)}% after delay; +{retention_gain}% vs initial)."
        elif del_acc >= 55.0 and retention_gain > 0:
            outcome = "partial_retention"
            summary = f"{topic} improved over baseline (+{retention_gain}%), with {post_revision_decay}% decay since revision."
        else:
            outcome = "relapsed"
            summary = f"{topic} dropped to {round(del_acc, 1)}% on delayed reassessment; another revision cycle is needed."

    return {
        "topic": topic,
        "stages": {
            "initial_learning_percent": round(init_acc, 1),
            "immediate_reassessment_percent": round(imm_acc, 1) if imm_acc is not None else None,
            "delayed_reassessment_percent": round(del_acc, 1) if del_acc is not None else None,
        },
        "days_between_immediate_and_delayed": days_between_immediate_and_delayed,
        "retention_gain_percent": retention_gain,
        "post_revision_decay_percent": post_revision_decay,
        "retention_outcome": outcome,
        "summary": summary,
        "round5_improvement_metrics": base_eval,
    }
