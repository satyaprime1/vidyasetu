"""Unified AI Project Feasibility, Resource & Safety Auditor."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph
from ai.project_learning.budget_validator import validate_project_budget
from ai.project_learning.concept_project_mapper import _SAFE_PROJECT_CATALOG
from ai.project_learning.difficulty_evaluator import evaluate_project_difficulty
from ai.project_learning.project_improvement_engine import suggest_project_improvements
from ai.project_learning.project_planner import generate_project_plan
from ai.project_learning.project_safety_auditor import audit_project_safety
from ai.project_learning.resource_validator import validate_project_resources


def audit_project_feasibility(
    *,
    project_id: str | None = None,
    project_spec: dict[str, Any] | None = None,
    student_level: str = "Beginner",
    mastered_concepts: list[str] | None = None,
    available_resources: list[str] | None = None,
    unavailable_resources: list[str] | None = None,
    student_budget: float | None = None,
    verified_pricing: dict[str, float] | None = None,
    adult_supervision: bool = False,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Audit feasibility, resources, budget, difficulty, and safety before implementation."""
    spec: dict[str, Any] = {}
    if project_spec:
        spec = dict(project_spec)
    elif project_id:
        cat = next((dict(p) for p in _SAFE_PROJECT_CATALOG if p["project_id"] == project_id), None)
        if cat is None:
            return {
                "project_id": project_id,
                "feasibility_status": "invalid_project",
                "review_required": True,
                "explanation": f"Unknown project_id '{project_id}'.",
            }
        plan = generate_project_plan(project_id, verified_pricing=verified_pricing)
        spec = {**cat, **plan}

    pid = str(spec.get("project_id") or project_id or "custom_project")
    req_comps = list(spec.get("required_components") or [])

    res_check = validate_project_resources(
        req_comps,
        available_resources=available_resources,
        unavailable_resources=unavailable_resources,
    )
    budget_check = validate_project_budget(
        req_comps,
        student_budget=student_budget,
        verified_pricing=verified_pricing,
    )
    diff_check = evaluate_project_difficulty(
        spec,
        student_level=student_level,
        mastered_concepts=mastered_concepts,
        adult_supervision=adult_supervision,
        graph=graph,
    )
    safety_check = audit_project_safety(spec)

    issues: list[str] = []
    if safety_check["safety_status"] in ("unsafe_rejected", "uncertain_review_required"):
        issues.extend(h["reason"] for h in safety_check["hazards"])
    if res_check["resource_status"] == "missing_resources":
        issues.append(f"Missing required component(s): {', '.join(res_check['missing_components'])}.")
    if budget_check["budget_status"] == "over_budget":
        issues.append(budget_check["note"])
    if diff_check["difficulty_status"] in ("Requires simplification", "Not suitable"):
        issues.append(diff_check["reason"])

    if safety_check["safety_status"] == "unsafe_rejected":
        feasibility_status = "rejected_unsafe"
    elif safety_check["safety_status"] == "uncertain_review_required":
        feasibility_status = "review_required_uncertain_safety"
    elif (
        res_check["resource_status"] == "missing_resources"
        or budget_check["budget_status"] == "over_budget"
        or diff_check["difficulty_status"] == "Not suitable"
    ):
        feasibility_status = "not_feasible_as_planned"
    elif (
        res_check["resource_status"] == "alternatives_available"
        or diff_check["difficulty_status"] in ("Suitable with guidance", "Requires simplification")
    ):
        feasibility_status = "feasible_with_adjustments"
    else:
        feasibility_status = "feasible"

    improvements: list[str] = []
    if feasibility_status != "feasible":
        for comp, alt in res_check["alternative_components"].items():
            improvements.append(f"Substitute '{comp}' with: {alt}")
        if diff_check["difficulty_status"] in ("Requires simplification", "Not suitable"):
            improvements.append("Simplify to a 3V single-LED closed circuit before adding sensors.")
        if budget_check["budget_status"] == "over_budget":
            improvements.append("Remove optional materials or use recycled cardboard/paperclip switches.")
        if pid in ("proj_elec_led_circuit", "proj_elec_conductivity_tester"):
            imp = suggest_project_improvements(
                project_id=pid,
                observed_results="Pre-implementation audit adjustment.",
                unavailable_resources=unavailable_resources,
            )
            improvements.extend(imp.get("suggested_improvements", []))

    review_required = safety_check["safety_status"] in ("unsafe_rejected", "uncertain_review_required")

    return {
        "project_id": pid,
        "feasibility_status": feasibility_status,
        "difficulty_status": diff_check["difficulty_status"],
        "resource_status": res_check["resource_status"],
        "estimated_budget": budget_check,
        "safety_status": safety_check["safety_status"],
        "identified_issues": issues,
        "required_components": req_comps,
        "missing_components": res_check["missing_components"],
        "improvement_suggestions": improvements,
        "safe_alternatives": safety_check["safe_alternatives"] + list(res_check["alternative_components"].values()),
        "supervision_requirements": safety_check["supervision_requirements"],
        "explanation": (
            f"Feasibility: {feasibility_status}. {diff_check['reason']} "
            f"Safety: {safety_check['safety_status']}."
        ),
        "review_required": review_required,
        "source": "local_feasibility_auditor",
        "gemini_called": False,
    }
