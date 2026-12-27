"""Competency-driven weekly learning roadmap connecting all VidyaSetu AI engines."""

from __future__ import annotations

from typing import Any

_PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}

_COMPETENCY_ENGINE_MAP: dict[str, dict[str, str]] = {
    "conceptual_understanding": {
        "engine": "AdaptiveMultimodalStudio & RetentionIntelligenceEngine",
        "activity_type": "lesson_review_and_spaced_quiz",
        "default_minutes": "20",
    },
    "scientific_inquiry": {
        "engine": "VirtualLab & WhatIfChallengeEngine",
        "activity_type": "guided_virtual_experiment",
        "default_minutes": "25",
    },
    "practical_application": {
        "engine": "ProjectMentorEngine & FeasibilityAuditor",
        "activity_type": "safe_low_voltage_project",
        "default_minutes": "35",
    },
    "communication_and_teach_back": {
        "engine": "OralVivaSession & SocraticDebateSession",
        "activity_type": "teach_back_or_socratic_debate",
        "default_minutes": "15",
    },
    "analytical_problem_solving": {
        "engine": "ExamReadinessEngine",
        "activity_type": "numerical_and_mock_practice",
        "default_minutes": "25",
    },
}


def generate_competency_roadmap(
    passport: dict[str, Any],
    *,
    focus_topic: str = "Electric Current",
    weekly_minutes: int | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Build an explainable competency roadmap without inventing unavailable study time."""
    recs = list(passport.get("development_recommendations") or [])
    recs.sort(key=lambda r: (_PRIORITY_RANK.get(r.get("priority", "low"), 9), r["competency_id"]))

    roadmap_steps: list[dict[str, Any]] = []
    remaining_minutes = int(weekly_minutes) if weekly_minutes is not None else None

    for idx, rec in enumerate(recs, start=1):
        comp_id = rec["competency_id"]
        mapping = _COMPETENCY_ENGINE_MAP.get(comp_id, {})
        est_mins = int(mapping.get("default_minutes") or 20)

        if remaining_minutes is not None and est_mins > remaining_minutes:
            if remaining_minutes < 10:
                break
            allocated = remaining_minutes
        else:
            allocated = est_mins if remaining_minutes is not None else None

        if remaining_minutes is not None:
            remaining_minutes = max(0, remaining_minutes - (allocated or 0))

        roadmap_steps.append({
            "step": idx,
            "competency_id": comp_id,
            "competency_name": rec["competency_name"],
            "priority": rec["priority"],
            "focus_topic": focus_topic,
            "target_engine": mapping.get("engine", "VidyaSetuAI"),
            "activity_type": mapping.get("activity_type", "guided_practice"),
            "allocated_minutes": allocated,
            "action": rec["recommended_action"],
            "reason": rec["reason"],
        })

    return {
        "student_id": passport.get("student_id"),
        "focus_topic": focus_topic,
        "language": language,
        "weekly_minutes_budget": weekly_minutes,
        "total_allocated_minutes": (
            sum(s["allocated_minutes"] or 0 for s in roadmap_steps)
            if weekly_minutes is not None
            else None
        ),
        "steps": roadmap_steps,
        "offline_supported": True,
        "gemini_called": False,
    }
