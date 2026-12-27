"""Competency mastery analysis, skill gap identification, and recommendations."""

from __future__ import annotations

from typing import Any

from ai.competency_passport.competency_framework import COMPETENCY_DEFINITIONS

_RECOMMENDED_ACTIONS: dict[str, str] = {
    "conceptual_understanding": "Complete a spaced-revision quiz and review simplified lesson notes.",
    "scientific_inquiry": "Run a guided virtual lab experiment and attempt a What-If prediction challenge.",
    "practical_application": "Select a safe low-voltage Beginner project and complete verified milestones.",
    "communication_and_teach_back": "Explain the concept in your own words using Teach-Back or Oral Viva.",
    "analytical_problem_solving": "Practice numerical step-by-step problems and take a personalized mock exam.",
}


def _classify_proficiency(mean_ratio: float, count: int, min_count: int) -> str:
    if count < min_count:
        return "insufficient_evidence"
    if mean_ratio >= 0.85:
        return "exemplary"
    if mean_ratio >= 0.70:
        return "proficient"
    if mean_ratio >= 0.50:
        return "developing"
    return "emerging"


def analyze_competency_mastery(aggregated_evidence: dict[str, Any]) -> dict[str, Any]:
    """Compute explainable competency proficiency, skill gaps, and next actions."""
    by_comp = aggregated_evidence.get("evidence_by_competency", {})
    profiles: list[dict[str, Any]] = []
    strengths: list[str] = []
    gaps: list[dict[str, Any]] = []
    insufficient: list[str] = []
    recommendations: list[dict[str, str]] = []

    for comp_id, meta in COMPETENCY_DEFINITIONS.items():
        records = by_comp.get(comp_id, [])
        count = len(records)
        min_req = int(meta["min_evidence_count"])
        mean_ratio = (sum(r["score_ratio"] for r in records) / count) if count else 0.0
        proficiency = _classify_proficiency(mean_ratio, count, min_req)
        sources_used = sorted({r["source_type"] for r in records})

        if proficiency in ("proficient", "exemplary"):
            strengths.append(meta["name"])
        elif proficiency == "insufficient_evidence":
            insufficient.append(meta["name"])
            recommendations.append({
                "competency_id": comp_id,
                "competency_name": meta["name"],
                "priority": "medium",
                "reason": f"Only {count} verified record(s); minimum {min_req} needed to assess {meta['name']}.",
                "recommended_action": _RECOMMENDED_ACTIONS[comp_id],
            })
        else:
            gaps.append({
                "competency_id": comp_id,
                "competency_name": meta["name"],
                "proficiency": proficiency,
                "mean_score_percent": round(mean_ratio * 100.0, 1),
            })
            recommendations.append({
                "competency_id": comp_id,
                "competency_name": meta["name"],
                "priority": "high",
                "reason": f"{meta['name']} is at '{proficiency}' ({round(mean_ratio * 100.0, 1)}%) across {count} record(s).",
                "recommended_action": _RECOMMENDED_ACTIONS[comp_id],
            })

        profiles.append({
            "competency_id": comp_id,
            "name": meta["name"],
            "proficiency": proficiency,
            "evidence_count": count,
            "min_evidence_required": min_req,
            "mean_score_percent": round(mean_ratio * 100.0, 1) if count else None,
            "evidence_sources": sources_used,
            "explanation": (
                f"Based on {count} verified record(s) from {', '.join(sources_used)}."
                if count
                else "No verified evidence recorded yet."
            ),
        })

    return {
        "competency_profiles": profiles,
        "demonstrated_strengths": strengths,
        "skill_gaps": gaps,
        "insufficient_evidence_areas": insufficient,
        "development_recommendations": recommendations,
    }
