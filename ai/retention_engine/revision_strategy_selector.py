"""Adaptive revision strategy selector for longitudinal retention."""

from __future__ import annotations

from typing import Any

REVISION_STRATEGIES = (
    "ACTIVE_RECALL",
    "SHORT_CONCEPT_REVIEW",
    "STEP_BY_STEP_REEXPLANATION",
    "EXAMPLE_BASED_REVISION",
    "PREREQUISITE_REVIEW",
    "MISCONCEPTION_CORRECTION",
    "APPLICATION_PRACTICE",
    "MIXED_REVISION",
)


def select_revision_strategy(
    concept_profile: dict[str, Any],
    *,
    retention_prediction: dict[str, Any] | None = None,
    prerequisite_plan: dict[str, Any] | None = None,
    preferred_language: str = "en",
) -> dict[str, Any]:
    """Select an explainable revision strategy from longitudinal evidence."""
    topic = concept_profile.get("topic", "General")
    state = concept_profile.get("state", "insufficient_evidence")
    recent_acc = float(concept_profile.get("recent_accuracy_percent") or 0.0)
    mistakes = int(concept_profile.get("repeated_mistakes") or 0)
    misconceptions = concept_profile.get("misconception_tags") or []
    prereq_needed = bool(prerequisite_plan and prerequisite_plan.get("prerequisite_review_needed"))

    if prereq_needed:
        strategy = "PREREQUISITE_REVIEW"
        reason = f"Weak or unverified prerequisite(s) detected before revising {topic}."
    elif misconceptions or (mistakes >= 2 and recent_acc < 55.0):
        if recent_acc < 50.0 and not misconceptions:
            strategy = "STEP_BY_STEP_REEXPLANATION"
            reason = f"Low recent accuracy ({recent_acc}%) with repeated errors; re-explain {topic} step by step."
        else:
            strategy = "MISCONCEPTION_CORRECTION"
            reason = f"Repeated mistakes or tagged misconceptions detected in {topic}."
    elif state == "retention_decline":
        if recent_acc >= 60.0:
            strategy = "ACTIVE_RECALL"
            reason = f"Previously understood {topic} shows decay; use active recall to strengthen memory."
        else:
            strategy = "STEP_BY_STEP_REEXPLANATION"
            reason = f"Significant accuracy drop in {topic} ({recent_acc}%); rebuild understanding step by step."
    elif state == "requires_reassessment":
        strategy = "SHORT_CONCEPT_REVIEW"
        reason = f"{topic} needs a quick concept refresher followed by reassessment."
    elif state == "newly_learned":
        strategy = "APPLICATION_PRACTICE"
        reason = f"{topic} was recently learned; reinforce through application practice."
    elif state == "currently_understood":
        strategy = "MIXED_REVISION"
        reason = f"{topic} is well understood; include in mixed spaced revision."
    else:
        strategy = "EXAMPLE_BASED_REVISION"
        reason = f"Insufficient longitudinal history for {topic}; start with relatable examples."

    return {
        "topic": topic,
        "strategy": strategy,
        "reason": reason,
        "preferred_language": preferred_language,
        "forgetting_risk": (retention_prediction or {}).get("forgetting_risk"),
        "offline_supported": True,
    }
