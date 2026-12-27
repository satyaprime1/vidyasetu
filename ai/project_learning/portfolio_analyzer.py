"""AI Project Portfolio Intelligence summarizing verified student achievements."""

from __future__ import annotations

from typing import Any


def build_project_portfolio_entry(
    *,
    project_title: str,
    concepts_applied: list[str],
    verified_milestones: list[dict[str, Any]],
    evaluation_result: dict[str, Any],
    challenges_encountered: list[str] | None = None,
    solutions_attempted: list[str] | None = None,
    final_reflection: str | None = None,
) -> dict[str, Any]:
    """Build a portfolio summary strictly from verified milestones and evaluations."""
    completed_stages = [
        m["stage_id"]
        for m in verified_milestones
        if m.get("completed") is True
    ]
    eval_approved = evaluation_result.get("approved") is True
    achieved_concepts = list(evaluation_result.get("learning_objectives_achieved") or [])

    demonstrated_skills: list[str] = []
    if completed_stages:
        demonstrated_skills.append(f"Completed {len(completed_stages)} verified project milestone(s).")
    if achieved_concepts:
        demonstrated_skills.append(f"Applied concepts: {', '.join(achieved_concepts)}.")
    if solutions_attempted:
        demonstrated_skills.append("Documented practical troubleshooting steps.")

    if not demonstrated_skills:
        portfolio_status = "incomplete_evidence"
    elif eval_approved and len(completed_stages) >= 2:
        portfolio_status = "verified_project_completion"
    else:
        portfolio_status = "in_progress"

    return {
        "project_title": project_title,
        "portfolio_status": portfolio_status,
        "concepts_applied": list(concepts_applied),
        "completed_milestones": completed_stages,
        "challenges_encountered": list(challenges_encountered or []),
        "solutions_attempted": list(solutions_attempted or []),
        "skills_demonstrated": demonstrated_skills,
        "evaluation_score": evaluation_result.get("score"),
        "final_reflection": (final_reflection or "").strip() or None,
    }
