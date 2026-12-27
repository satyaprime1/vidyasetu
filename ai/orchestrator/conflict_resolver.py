"""Features G & J — Optimised Conflict Resolution & AI Decision Transparency."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

DEFAULT_ENGINE_PRIORITIES: dict[str, int] = {
    "misconception": 100,
    "prerequisite": 90,
    "retention": 80,
    "exam": 70,
    "project": 60,
    "competency": 55,
    "multimodal": 50,
}


def resolve_recommendation_conflicts(
    recommendations: list[dict[str, Any]],
    *,
    learner_state: dict[str, Any] | None = None,
    priorities: dict[str, int] | None = None,
    graph: ConceptGraph | None = None,
    min_evidence_count: int = 1,
) -> dict[str, Any]:
    """Resolve conflicting AI engine recommendations transparently, or abstain if evidence is insufficient."""
    if not recommendations:
        return {
            "status": "abstained",
            "abstained": True,
            "reason": "No engine recommendations or evidence provided.",
            "selected_recommendation": None,
            "conflicts_detected": [],
            "alternative_recommendations": [],
        }

    cg = graph or build_class8_curriculum_graph()
    prio = dict(DEFAULT_ENGINE_PRIORITIES)
    if priorities:
        prio.update(priorities)

    sufficient_recs = [
        r for r in recommendations
        if not r.get("insufficient_evidence") and len(r.get("evidence", [])) >= min_evidence_count
    ]
    if not sufficient_recs:
        return {
            "status": "abstained",
            "abstained": True,
            "reason": "Abstaining because available engines report insufficient evidence.",
            "selected_recommendation": None,
            "conflicts_detected": [
                {
                    "engines": [r.get("engine", "unknown") for r in recommendations],
                    "issue": "insufficient_evidence",
                }
            ],
            "alternative_recommendations": recommendations,
        }

    distinct_actions = {r.get("action") for r in sufficient_recs}
    distinct_topics = {r.get("topic") for r in sufficient_recs if r.get("topic")}
    conflicts_detected: list[dict[str, Any]] = []
    if len(distinct_actions) > 1 or len(distinct_topics) > 1:
        conflicts_detected.append(
            {
                "engines": [r.get("engine", "unknown") for r in sufficient_recs],
                "competing_actions": sorted(str(a) for a in distinct_actions if a),
                "competing_topics": sorted(str(t) for t in distinct_topics),
            }
        )

    mastery = (learner_state or {}).get("topic_mastery", {})
    mastered_set = {
        t for t, info in mastery.items()
        if info.get("predicted", {}).get("longitudinal_state") == "mastered"
        or (info.get("observed", {}).get("accuracy_percent") or 0) >= 80.0
    }

    def _rank_key(rec: dict[str, Any]) -> tuple[float, float, str]:
        eng = str(rec.get("engine") or "").lower()
        base_prio = float(prio.get(eng, 40))
        conf = float(rec.get("confidence", 0.5))
        topic = rec.get("topic")
        prereq_penalty = 0.0
        if topic and topic in cg.nodes and rec.get("action") in {"ATTEMPT_MOCK_EXAM", "EXPLORE_ADVANCED_CONCEPT"}:
            missing = cg.find_missing_prerequisites(topic, mastered_set)
            if missing:
                prereq_penalty = 30.0
        return (-(base_prio + conf * 10.0 - prereq_penalty), -conf, str(rec.get("action") or ""))

    ranked = sorted(sufficient_recs, key=_rank_key)
    winner = ranked[0]
    alternatives = [r for r in recommendations if r is not winner]

    return {
        "status": "resolved",
        "abstained": False,
        "selected_recommendation": winner,
        "conflicts_detected": conflicts_detected,
        "alternative_recommendations": alternatives,
        "resolution_rationale": (
            f"Selected '{winner.get('action')}' from '{winner.get('engine')}' "
            f"based on configured priority and available evidence"
            + (" while respecting prerequisites." if conflicts_detected else ".")
        ),
    }


def build_decision_explanation(
    *,
    selected_action: str,
    related_concept: str | None,
    reasons: list[str],
    supporting_evidence: list[str],
    evidence_timestamps: dict[str, str | None] | None = None,
    expected_outcome: str,
    confidence: float,
    alternative_action: dict[str, Any] | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Build a concise, evidence-grounded student-facing explanation without internal leakage."""
    bounded_conf = round(max(0.0, min(1.0, float(confidence))), 2)
    uncertainty = (
        "high_uncertainty"
        if not supporting_evidence or bounded_conf < 0.45
        else ("moderate_uncertainty" if bounded_conf < 0.75 else "low_uncertainty")
    )

    concise_reason = " ".join(reasons) if reasons else "Insufficient evidence for detailed rationale."
    if language.lower() == "te":
        student_summary = f"సూచించిన అభ్యాస చర్య: {selected_action} ({related_concept or 'ప్రధాన అంశం'}). కారణం: {concise_reason}"
    else:
        student_summary = f"Recommended: {selected_action} on {related_concept or 'core concept'}. {concise_reason}"

    relevant_ts = None
    if evidence_timestamps and related_concept and related_concept in evidence_timestamps:
        relevant_ts = evidence_timestamps[related_concept]

    return {
        "selected_action": selected_action,
        "related_concepts": [related_concept] if related_concept else [],
        "related_concept": related_concept,
        "reason": concise_reason,
        "student_summary": student_summary,
        "supporting_evidence": list(supporting_evidence),
        "evidence_timestamp": relevant_ts,
        "expected_outcome": expected_outcome,
        "confidence": bounded_conf,
        "uncertainty": uncertainty,
        "alternative_action": alternative_action,
    }
