"""Explainable AI recommendation generator grounded in graph + gap predictions."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph
from ai.cognitive_engine.teaching_strategy_selector import select_teaching_strategy


def generate_explainable_recommendations(
    *,
    concept_graph: ConceptGraph,
    topic_profiles: list[dict[str, Any]],
    gap_predictions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Build detailed, evidence-backed recommendations with prerequisites and objectives."""

    profile_map = {tp["topic"]: tp for tp in topic_profiles if isinstance(tp, dict) and tp.get("topic")}
    recommendations: list[dict[str, Any]] = []

    for pred in gap_predictions:
        cid = pred["concept"]
        risk = pred["risk_level"]
        if risk in {"insufficient_data", "low"}:
            continue

        node = concept_graph.nodes.get(cid)
        weak_prereqs = pred.get("weak_prerequisites") or []
        target_topic = weak_prereqs[0] if weak_prereqs else cid
        target_node = concept_graph.nodes.get(target_topic)
        direct_prof = profile_map.get(cid, {})

        strat = select_teaching_strategy(
            mastery_status=str(direct_prof.get("status") or "needs_revision"),
            error_count=int(direct_prof.get("misses", 0)),
            complexity=target_node.complexity if target_node else "medium",
            has_learning_gap=bool(weak_prereqs),
        )

        if weak_prereqs:
            reason = (
                f"Predicted {risk} difficulty in {cid} because prerequisite '{weak_prereqs[0]}' "
                "shows weak performance."
            )
            action = f"Review the foundational definition of {weak_prereqs[0]} before practicing {cid}."
        else:
            reason = "; ".join(pred["supporting_evidence"])
            action = f"Review {target_topic} using {strat['strategy'].lower().replace('_', ' ')} and complete a short practice quiz."

        recommendations.append(
            {
                "recommended_topic": target_topic,
                "related_lesson": target_node.lesson_id if target_node else (node.lesson_id if node else None),
                "prerequisite_concept": weak_prereqs[0] if weak_prereqs else None,
                "reason": reason,
                "supporting_evidence": pred["supporting_evidence"],
                "expected_learning_objective": f"Build reliable understanding of {target_topic}.",
                "recommended_action": action,
                "teaching_strategy": strat["strategy"],
                "priority": "high" if risk == "high" else "medium",
            }
        )

    return recommendations
