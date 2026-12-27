"""Rule-based, independently testable Teaching Strategy Selector."""

from __future__ import annotations

from typing import Any

TEACHING_STRATEGIES = (
    "SIMPLE_EXPLANATION",
    "STEP_BY_STEP_TEACHING",
    "REAL_WORLD_EXAMPLE",
    "ANALOGY_BASED_EXPLANATION",
    "SOCRATIC_QUESTIONING",
    "VISUAL_DESCRIPTION",
    "TARGETED_PRACTICE",
    "REVISION_MODE",
)


def select_teaching_strategy(
    *,
    mastery_status: str = "insufficient_data",
    error_count: int = 0,
    complexity: str = "medium",
    has_learning_gap: bool = False,
    previous_outcome: str | None = None,
) -> dict[str, Any]:
    """Select an appropriate educational strategy without depending on Gemini."""

    if previous_outcome == "struggled" or error_count >= 3:
        strategy = "ANALOGY_BASED_EXPLANATION"
        reason = "Repeated difficulty detected; switching to a relatable analogy before retrying."
    elif has_learning_gap:
        strategy = "SIMPLE_EXPLANATION"
        reason = "Prerequisite learning gap detected; starting with a simple explanation."
    elif mastery_status == "needs_revision":
        strategy = "REVISION_MODE"
        reason = "Low accuracy on topic; entering structured revision mode."
    elif complexity == "high" or error_count == 2:
        strategy = "STEP_BY_STEP_TEACHING"
        reason = "High complexity or repeated errors; breaking concept into numbered steps."
    elif mastery_status == "developing":
        strategy = "SOCRATIC_QUESTIONING"
        reason = "Developing mastery; using Socratic questions to deepen reasoning."
    elif mastery_status == "mastered":
        strategy = "TARGETED_PRACTICE"
        reason = "Topic mastered; reinforcing with targeted application practice."
    else:
        strategy = "REAL_WORLD_EXAMPLE"
        reason = "New or low-data topic; introducing concept with a relatable real-world example."

    return {
        "strategy": strategy,
        "reason": reason,
    }
