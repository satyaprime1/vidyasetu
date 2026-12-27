"""Prerequisite-aware revision ordering built on Round 5 ConceptGraph."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph


def plan_prerequisite_aware_revision(
    target_topic: str,
    longitudinal_profile: dict[str, Any],
    *,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Order revision so weak or declining prerequisites are revised before target_topic."""
    active_graph = graph or build_class8_curriculum_graph()
    profiles_by_lower = {
        cp["topic"].strip().lower(): cp
        for cp in longitudinal_profile.get("concept_profiles", [])
    }

    # ConceptGraph.get_learning_sequence handles topological ordering & cycle safety.
    if target_topic in active_graph.nodes:
        sequence = active_graph.get_learning_sequence(target_topic)
        direct_prereqs = active_graph.get_prerequisites(target_topic)
    else:
        sequence = [target_topic]
        direct_prereqs = []

    weak_prereqs: list[dict[str, Any]] = []
    ordered_steps: list[dict[str, Any]] = []

    for concept in sequence:
        if concept.strip().lower() == target_topic.strip().lower():
            continue
        cp = profiles_by_lower.get(concept.strip().lower())
        if cp is None:
            weak_prereqs.append({
                "topic": concept,
                "reason": f"Prerequisite '{concept}' has no recorded learning history.",
                "state": "insufficient_evidence",
            })
            ordered_steps.append({
                "topic": concept,
                "role": "prerequisite",
                "action": "quick_prerequisite_check",
            })
        elif cp.get("state") in ("retention_decline", "requires_reassessment") or (
            cp.get("recent_accuracy_percent", 0.0) < 70.0
        ):
            weak_prereqs.append({
                "topic": concept,
                "reason": (
                    f"Prerequisite '{concept}' is in state '{cp.get('state')}' "
                    f"({cp.get('recent_accuracy_percent')}% recent accuracy)."
                ),
                "state": cp.get("state"),
            })
            ordered_steps.append({
                "topic": concept,
                "role": "prerequisite",
                "action": "revise_prerequisite_first",
            })

    ordered_steps.append({
        "topic": target_topic,
        "role": "target",
        "action": "revise_target_concept",
    })

    return {
        "target_topic": target_topic,
        "direct_prerequisites": direct_prereqs,
        "weak_or_missing_prerequisites": weak_prereqs,
        "ordered_revision_sequence": [step["topic"] for step in ordered_steps],
        "revision_steps": ordered_steps,
        "prerequisite_review_needed": len(weak_prereqs) > 0,
    }
