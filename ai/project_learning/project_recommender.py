"""Personalised project recommender respecting student level and resource limits."""

from __future__ import annotations

from typing import Any

from ai.project_learning.concept_project_mapper import map_concepts_to_projects

_LEVEL_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


def recommend_projects(
    *,
    student_level: str = "Beginner",
    studied_concepts: list[str] | None = None,
    lesson_id: str | None = None,
    unavailable_resources: list[str] | None = None,
    completed_project_ids: list[str] | None = None,
    interests: list[str] | None = None,
    limit: int = 3,
) -> dict[str, Any]:
    """Recommend suitable projects while excluding unavailable resources."""
    candidates = map_concepts_to_projects(concepts=studied_concepts, lesson_id=lesson_id)
    if not candidates:
        candidates = map_concepts_to_projects()

    unavail = {r.strip().lower() for r in (unavailable_resources or []) if r and r.strip()}
    completed = {p.strip().lower() for p in (completed_project_ids or []) if p}
    interest_set = {i.strip().lower() for i in (interests or []) if i}
    level_num = _LEVEL_RANK.get(student_level.title(), 1)

    eligible: list[dict[str, Any]] = []
    excluded_for_resources: list[dict[str, str]] = []

    for proj in candidates:
        if proj["project_id"].lower() in completed:
            continue

        missing_res = [
            comp for comp in proj["required_components"]
            if any(u in comp.lower() for u in unavail)
        ]
        if missing_res:
            excluded_for_resources.append({
                "project_id": proj["project_id"],
                "title": proj["title"],
                "excluded_reason": f"Requires unavailable resource(s): {', '.join(missing_res)}.",
            })
            continue

        proj_level_num = _LEVEL_RANK.get(proj["difficulty"], 1)
        if proj_level_num > level_num:
            continue

        score = 10
        if interest_set and any(
            i in proj["title"].lower() or any(i in a.lower() for a in proj["practical_applications"])
            for i in interest_set
        ):
            score += 5
        if proj_level_num == level_num:
            score += 3

        reason = (
            f"Matches {student_level} level and reinforces {', '.join(proj['concepts'])} "
            f"with locally available low-cost components."
        )
        eligible.append({
            **proj,
            "suitability_score": score,
            "suitability_reason": reason,
        })

    eligible.sort(key=lambda p: (-p["suitability_score"], p["title"]))
    return {
        "student_level": student_level,
        "recommendations": eligible[: max(1, int(limit))],
        "excluded_due_to_unavailable_resources": excluded_for_resources,
    }
