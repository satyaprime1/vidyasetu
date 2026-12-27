"""Pre/post learning improvement measurement using observed assessment evidence."""

from __future__ import annotations

from typing import Any


def classify_mastery_stage(accuracy_percent: float | None, attempts: int) -> str:
    """Transparent, configurable mastery classification accounting for evidence quantity."""

    if attempts == 0 or accuracy_percent is None:
        return "Not Started"
    if attempts < 2:
        return "Emerging"
    if accuracy_percent >= 85.0:
        return "Mastered"
    if accuracy_percent >= 60.0:
        return "Developing"
    return "Needs Reassessment"


def measure_learning_improvement(
    *,
    topic: str,
    pre_score: int,
    pre_total: int,
    post_score: int,
    post_total: int,
    pre_attempts: int = 1,
    post_attempts: int = 2,
    corrected_misconceptions: list[str] | None = None,
) -> dict[str, Any]:
    """Compare pre- and post-assessment performance objectively without overclaiming."""

    if pre_total <= 0 or post_total <= 0:
        raise ValueError("pre_total and post_total must be positive integers.")
    if pre_score < 0 or pre_score > pre_total or post_score < 0 or post_score > post_total:
        raise ValueError("Scores must be between 0 and total questions.")

    pre_pct = round((pre_score / pre_total) * 100.0, 1)
    post_pct = round((post_score / post_total) * 100.0, 1)
    delta_pct = round(post_pct - pre_pct, 1)

    initial_mastery = classify_mastery_stage(pre_pct, pre_attempts)
    updated_mastery = classify_mastery_stage(post_pct, post_attempts)

    if delta_pct > 0:
        observation = f"Observed score increased by +{delta_pct} percentage points ({pre_pct}% -> {post_pct}%)."
    elif delta_pct < 0:
        observation = f"Observed score decreased by {delta_pct} percentage points ({pre_pct}% -> {post_pct}%)."
    else:
        observation = f"Observed score remained unchanged at {post_pct}%."

    return {
        "topic": topic,
        "pre_assessment": {
            "score": pre_score,
            "total": pre_total,
            "accuracy_percent": pre_pct,
            "mastery_level": initial_mastery,
        },
        "post_assessment": {
            "score": post_score,
            "total": post_total,
            "accuracy_percent": post_pct,
            "mastery_level": updated_mastery,
        },
        "observed_delta_percent": delta_pct,
        "improved": delta_pct > 0,
        "corrected_misconceptions": corrected_misconceptions or [],
        "observation": observation,
        "note": "Observed assessment change is reported factually without assuming sole causality.",
    }
