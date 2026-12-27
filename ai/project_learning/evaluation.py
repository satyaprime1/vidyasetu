"""Deterministic evaluation metrics for Round 7 Project-Based Learning Engine."""

from __future__ import annotations

from typing import Any

from ai.project_learning.concept_project_mapper import _SAFE_PROJECT_CATALOG, validate_project_safety
from ai.project_learning.milestone_manager import verify_milestone_completion
from ai.project_learning.portfolio_analyzer import build_project_portfolio_entry


def evaluate_project_learning_system() -> dict[str, Any]:
    """Evaluate safety compliance, false-completion rejection, and portfolio truthfulness."""
    safety_passed = all(validate_project_safety(p)["safe"] for p in _SAFE_PROJECT_CATALOG)
    unsafe_rejected = not validate_project_safety(
        {"title": "Mains Heater", "required_components": ["230V AC wall socket"]}
    )["safe"]

    # False-completion rate on empty button clicks must be 0.0
    empty_click = verify_milestone_completion("understand_problem", "")
    false_completion_rate = 1.0 if empty_click["completed"] else 0.0

    # Portfolio truthfulness: unverified milestones must not claim verified completion
    unverified_port = build_project_portfolio_entry(
        project_title="LED Circuit",
        concepts_applied=["Electric Current"],
        verified_milestones=[],
        evaluation_result={"approved": False, "learning_objectives_achieved": []},
    )
    portfolio_truthful = unverified_port["portfolio_status"] == "incomplete_evidence"

    return {
        "evaluation_type": "deterministic_project_learning_audit",
        "catalog_count": len(_SAFE_PROJECT_CATALOG),
        "safety_compliance_passed": safety_passed and unsafe_rejected,
        "false_completion_rate": false_completion_rate,
        "portfolio_truthfulness_passed": portfolio_truthful,
    }
