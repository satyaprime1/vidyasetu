"""Evidence-backed explainability for exam readiness gaps and recommendations."""

from __future__ import annotations

from typing import Any


def explain_readiness_gaps(
    coverage_report: dict[str, Any],
    *,
    prerequisite_plans: dict[str, dict[str, Any]] | None = None,
    revision_strategies: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Produce human-readable, evidence-grounded explanations for every gap."""
    prereq_map = prerequisite_plans or {}
    strat_map = revision_strategies or {}
    explanations: list[dict[str, Any]] = []

    for topic_entry in coverage_report.get("topic_reports", []):
        status = topic_entry.get("status")
        if status == "Strongly Understood":
            continue
        topic = topic_entry["topic"]
        chapter = topic_entry["chapter"]
        p_plan = prereq_map.get(topic, {})
        weak_prereqs = [w["topic"] for w in p_plan.get("weak_or_missing_prerequisites", [])]
        strat = strat_map.get(topic, {}).get("strategy", "SHORT_CONCEPT_REVIEW")

        if status == "Requires Revision":
            activity = (
                f"Review prerequisite(s) ({', '.join(weak_prereqs)}) then practice {topic}."
                if weak_prereqs
                else f"Review {topic} using {strat.lower().replace('_', ' ')} and attempt a short assessment."
            )
            why = f"Unresolved gaps in {topic} reduce overall readiness in chapter '{chapter}'."
        elif status == "Not Started":
            activity = f"Study the downloaded lesson for {topic} in chapter '{chapter}'."
            why = f"{topic} is part of the syllabus and has not been covered yet."
        else:
            activity = f"Complete an active-recall check on {topic} to consolidate understanding."
            why = f"{topic} needs further practice to move from '{status}' to 'Strongly Understood'."

        explanations.append({
            "chapter": chapter,
            "topic": topic,
            "status": status,
            "reason": "; ".join(topic_entry.get("evidence") or [f"Topic status is {status}."]),
            "why_it_matters": why,
            "prerequisite_involved": weak_prereqs[0] if weak_prereqs else None,
            "recommended_activity": activity,
        })

    return explanations
