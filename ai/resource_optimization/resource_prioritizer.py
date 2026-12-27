"""Feature 5 — Offline Learning Resource Prioritisation."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph


def prioritize_offline_resources(
    *,
    available_resources: list[dict[str, Any]],
    learner_state: dict[str, Any],
    upcoming_journey: dict[str, Any] | None = None,
    cached_explanations: dict[str, Any] | None = None,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Generate a duplicate-free, evidence-driven offline learning-resource manifest."""
    if not available_resources:
        return {
            "offline_mode": True,
            "manifest": [],
            "missing_resources": [],
            "total_prioritized": 0,
        }

    cg = graph or build_class8_curriculum_graph()
    mastery = learner_state.get("topic_mastery", {})
    high_risk = set(learner_state.get("retention_estimates", {}).get("high_risk_topics", []))
    goal_topics = {
        str(g.get("topic") or "").strip()
        for g in learner_state.get("goals", [])
        if isinstance(g, dict) and g.get("topic")
    }
    upcoming_concepts = {
        str(a.get("concept") or "").strip()
        for a in (upcoming_journey or {}).get("activities", [])
        if isinstance(a, dict) and a.get("status") != "completed" and a.get("concept")
    }
    cached_keys = set((cached_explanations or {}).keys())

    # Include prerequisite concepts of upcoming/goal topics
    needed_prereqs: set[str] = set()
    for t in goal_topics | upcoming_concepts:
        if t in cg.nodes:
            needed_prereqs.update(cg.get_prerequisites(t))

    seen_ids: set[str] = set()
    ranked: list[dict[str, Any]] = []

    for res in available_resources:
        if not isinstance(res, dict):
            continue
        rid = str(res.get("resource_id") or res.get("lesson_id") or "").strip()
        if not rid or rid in seen_ids:
            continue  # Duplicate resource prevention
        seen_ids.add(rid)

        topic = str(res.get("topic") or "").strip()
        score = 10.0
        reasons: list[str] = []

        acc = mastery.get(topic, {}).get("observed", {}).get("accuracy_percent")
        if acc is not None and acc < 60.0:
            score += 40.0
            reasons.append(f"Weak topic ({acc}%).")
        if topic in high_risk:
            score += 30.0
            reasons.append("High forgetting risk in revision schedule.")
        if topic in upcoming_concepts:
            score += 25.0
            reasons.append("Required for upcoming learning journey activity.")
        if topic in goal_topics:
            score += 20.0
            reasons.append("Aligns with student learning goal.")
        if topic in needed_prereqs:
            score += 15.0
            reasons.append("Prerequisite for target concept.")
        if rid in cached_keys or topic in cached_keys:
            score += 5.0
            reasons.append("Cached explanation already available.")

        ranked.append(
            {
                "resource_id": rid,
                "title": res.get("title") or rid,
                "topic": topic or None,
                "resource_type": res.get("resource_type") or "lesson",
                "priority_score": round(score, 2),
                "already_cached": rid in cached_keys or topic in cached_keys,
                "reasons": reasons or ["General curriculum availability."],
            }
        )

    ranked.sort(key=lambda r: (-r["priority_score"], r["resource_id"]))

    present_topics = {r["topic"] for r in ranked if r.get("topic")}
    missing = sorted(t for t in (goal_topics | upcoming_concepts) if t and t not in present_topics)

    return {
        "offline_mode": True,
        "gemini_called": False,
        "manifest": ranked,
        "missing_resources": missing,
        "total_prioritized": len(ranked),
    }
