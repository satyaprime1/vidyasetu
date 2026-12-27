"""Structured AI project planning engine without fabricated costs or availability."""

from __future__ import annotations

from typing import Any

from ai.project_learning.concept_project_mapper import _SAFE_PROJECT_CATALOG


def generate_project_plan(
    project_id: str,
    *,
    verified_pricing: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Generate a complete, safety-checked project plan."""
    project = next(
        (dict(p) for p in _SAFE_PROJECT_CATALOG if p["project_id"] == project_id),
        None,
    )
    if project is None:
        return {
            "found": False,
            "error": f"Unknown project_id '{project_id}'.",
        }

    if verified_pricing:
        total = sum(float(verified_pricing.get(c, 0.0)) for c in project["required_components"])
        budget_info = {
            "status": "verified_partial_or_full",
            "estimated_total": round(total, 2),
            "note": "Calculated strictly from caller-supplied verified pricing.",
        }
    else:
        budget_info = {
            "status": "not_estimated",
            "estimated_total": None,
            "note": "Component prices vary by local market; pricing is not fabricated.",
        }

    steps = [
        "1. Understand the problem and review the core lesson concepts.",
        f"2. Gather safe components: {', '.join(project['required_components'])}.",
        "3. Sketch the layout or circuit diagram on paper before assembly.",
        "4. Assemble the model carefully following all safety precautions.",
        "5. Test the output and record observations in your notebook.",
        "6. Explain why the observed result happened using lesson concepts.",
    ]

    return {
        "found": True,
        "project_id": project["project_id"],
        "project_title": project["title"],
        "telugu_title": project["telugu_title"],
        "problem_statement": project["objective"],
        "learning_objectives": project["learning_outcomes"],
        "concept_background": project["concepts"],
        "required_components": project["required_components"],
        "estimated_budget": budget_info,
        "implementation_steps": steps,
        "expected_output": f"Working {project['title']} demonstrating {', '.join(project['concepts'])}.",
        "testing_procedure": "Verify connections/setup, run 3 trials, and record any failures or variations.",
        "safety_requirements": project["safety_precautions"],
        "expected_learning_outcomes": project["learning_outcomes"],
        "verified_vs_estimated_note": "Project steps and safety rules are verified curriculum templates; local component availability and prices depend on student access.",
    }
