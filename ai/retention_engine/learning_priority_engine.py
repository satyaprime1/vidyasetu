"""Bounded learning priority engine ranking revisions, prerequisites, and new lessons."""

from __future__ import annotations

from typing import Any


def rank_learning_priorities(
    *,
    revision_schedule: dict[str, Any],
    prerequisite_plans: dict[str, dict[str, Any]] | None = None,
    incomplete_lessons: list[str] | None = None,
    max_actions: int = 3,
) -> dict[str, Any]:
    """Rank next learning actions without overwhelming the student."""
    actions: list[dict[str, Any]] = []
    seen_targets: set[str] = set()
    prereq_map = prerequisite_plans or {}

    for item in revision_schedule.get("schedule", []):
        topic = item["topic"]
        norm = topic.strip().lower()
        if norm in seen_targets:
            continue

        # If a prerequisite needs review first, elevate the prerequisite ahead of the target.
        p_plan = prereq_map.get(topic)
        if p_plan and p_plan.get("prerequisite_review_needed"):
            for weak_p in p_plan.get("weak_or_missing_prerequisites", []):
                p_topic = weak_p["topic"]
                p_norm = p_topic.strip().lower()
                if p_norm not in seen_targets:
                    seen_targets.add(p_norm)
                    actions.append({
                        "action_type": "prerequisite_revision",
                        "target": p_topic,
                        "urgency_score": 95,
                        "priority": "high",
                        "reason": weak_p["reason"],
                    })

        if norm in seen_targets:
            continue
        seen_targets.add(norm)

        risk = item.get("forgetting_risk")
        urgency = 85 if item["priority"] == "high" else (60 if item["priority"] == "medium" else 25)
        if item.get("is_due_now"):
            urgency += 5
        if risk is not None:
            urgency += int(round(risk * 10))

        actions.append({
            "action_type": "spaced_revision",
            "target": topic,
            "urgency_score": urgency,
            "priority": item["priority"],
            "due_date": item["due_date"],
            "reason": item["reason"],
        })

    for lesson in incomplete_lessons or []:
        norm = str(lesson).strip().lower()
        if not norm or norm in seen_targets:
            continue
        seen_targets.add(norm)
        actions.append({
            "action_type": "new_lesson",
            "target": str(lesson),
            "urgency_score": 40,
            "priority": "medium",
            "reason": f"Complete unstarted/in-progress lesson '{lesson}'.",
        })

    actions.sort(key=lambda a: (-a["urgency_score"], a["target"]))
    capped = actions[: max(1, int(max_actions))]

    return {
        "recommended_actions": capped,
        "total_candidates": len(actions),
        "max_actions": max_actions,
    }
