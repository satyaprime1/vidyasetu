"""Feature E — Optimised Intervention Effectiveness Intelligence for VidyaSetu Round 10."""

from __future__ import annotations

from typing import Any

OUTCOME_CLASSES = (
    "EFFECTIVE",
    "PARTIALLY_EFFECTIVE",
    "NOT_EFFECTIVE",
    "INCONCLUSIVE",
    "INSUFFICIENT_EVIDENCE",
)


def evaluate_intervention_effectiveness(
    *,
    topic: str,
    selected_intervention: str,
    activity_completed: bool,
    selected_module: str | None = None,
    learning_activity: str | None = None,
    initial_assessment: dict[str, Any] | None = None,
    subsequent_assessment: dict[str, Any] | None = None,
    initial_competency_score: float | None = None,
    subsequent_competency_score: float | None = None,
    retention_outcome: dict[str, Any] | None = None,
    remaining_gaps: list[str] | None = None,
) -> dict[str, Any]:
    """Evaluate whether a learning intervention helped without falsely claiming causation."""
    gaps = list(remaining_gaps or [])

    base = {
        "topic": topic,
        "selected_action": selected_intervention,
        "selected_intervention": selected_intervention,
        "selected_module": selected_module,
        "learning_activity": learning_activity,
        "retention_outcome": retention_outcome,
        "remaining_gaps": gaps,
        "causation_claimed": False,
        "reliable_for_policy_update": False,
    }

    if not activity_completed:
        return {
            **base,
            "classification": "INSUFFICIENT_EVIDENCE",
            "reason": "Learning activity was not completed.",
            "score_delta": None,
            "competency_delta": None,
        }

    if not initial_assessment or not subsequent_assessment:
        return {
            **base,
            "classification": "INSUFFICIENT_EVIDENCE",
            "reason": "Both initial and subsequent assessments are required for comparison.",
            "score_delta": None,
            "competency_delta": None,
        }

    init_topic = str(initial_assessment.get("topic") or topic).strip().lower()
    sub_topic = str(subsequent_assessment.get("topic") or topic).strip().lower()
    init_type = str(initial_assessment.get("assessment_type") or "quiz").strip().lower()
    sub_type = str(subsequent_assessment.get("assessment_type") or "quiz").strip().lower()

    if init_topic != sub_topic or init_type != sub_type:
        return {
            **base,
            "classification": "INCONCLUSIVE",
            "reason": (
                f"Assessments are not directly comparable "
                f"({init_topic}/{init_type} vs {sub_topic}/{sub_type})."
            ),
            "score_delta": None,
            "competency_delta": None,
        }

    init_score = initial_assessment.get("score")
    init_total = initial_assessment.get("total_questions")
    sub_score = subsequent_assessment.get("score")
    sub_total = subsequent_assessment.get("total_questions")

    if (
        not isinstance(init_score, (int, float))
        or not isinstance(init_total, (int, float))
        or not isinstance(sub_score, (int, float))
        or not isinstance(sub_total, (int, float))
        or init_total <= 0
        or sub_total <= 0
    ):
        return {
            **base,
            "classification": "INSUFFICIENT_EVIDENCE",
            "reason": "Assessment scores or totals are invalid or missing.",
            "score_delta": None,
            "competency_delta": None,
        }

    init_pct = round((float(init_score) / float(init_total)) * 100.0, 2)
    sub_pct = round((float(sub_score) / float(sub_total)) * 100.0, 2)
    score_delta = round(sub_pct - init_pct, 2)

    comp_delta = None
    if isinstance(initial_competency_score, (int, float)) and isinstance(subsequent_competency_score, (int, float)):
        comp_delta = round(float(subsequent_competency_score) - float(initial_competency_score), 2)

    retention_stable = True
    if isinstance(retention_outcome, dict) and retention_outcome.get("forgetting_risk") == "high":
        retention_stable = False

    reliable = False
    if score_delta >= 20.0 and retention_stable and not gaps:
        classification = "EFFECTIVE"
        reliable = True
        reason = (
            f"Comparable {sub_type} performance on '{topic}' improved by +{score_delta} percentage points "
            "(observational correlation; causation is not claimed)."
        )
    elif score_delta >= 10.0 and (retention_stable or not gaps):
        classification = "PARTIALLY_EFFECTIVE"
        reliable = True
        reason = (
            f"Comparable {sub_type} performance on '{topic}' improved by +{score_delta} percentage points, "
            "though some gaps or retention risks remain."
        )
    elif score_delta <= 0.0 or (score_delta < 5.0 and gaps):
        classification = "NOT_EFFECTIVE"
        reliable = True
        reason = (
            f"Comparable {sub_type} performance on '{topic}' changed by {score_delta} percentage points "
            "with remaining gaps."
        )
    else:
        classification = "INCONCLUSIVE"
        reason = (
            f"Modest or mixed change ({score_delta} percentage points) or unstable retention; "
            "additional evidence needed."
        )

    return {
        **base,
        "classification": classification,
        "reason": reason,
        "initial_percent": init_pct,
        "subsequent_percent": sub_pct,
        "score_delta": score_delta,
        "competency_delta": comp_delta,
        "reliable_for_policy_update": reliable,
    }
