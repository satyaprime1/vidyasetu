"""Unified orchestrator for VidyaSetu AI Real-World Learning & Project Mentor Engine."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.project_learning.concept_project_mapper import map_concepts_to_projects
from ai.project_learning.cross_subject_engine import find_cross_subject_projects
from ai.project_learning.milestone_manager import verify_milestone_completion
from ai.project_learning.portfolio_analyzer import build_project_portfolio_entry
from ai.project_learning.problem_solver_evaluator import evaluate_project_reasoning
from ai.project_learning.project_feasibility_auditor import audit_project_feasibility
from ai.project_learning.project_mentor import guide_project_stage, troubleshoot_project_issue
from ai.project_learning.project_planner import generate_project_plan
from ai.project_learning.project_recommender import recommend_projects


class ProjectMentorEngine:
    """Offline-first project-based learning mentor and evaluator."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()

    def discover_and_recommend(
        self,
        *,
        student_level: str = "Beginner",
        studied_concepts: list[str] | None = None,
        lesson_id: str | None = None,
        unavailable_resources: list[str] | None = None,
        completed_project_ids: list[str] | None = None,
        interests: list[str] | None = None,
    ) -> dict[str, Any]:
        """Discover lesson-grounded projects and cross-subject connections."""
        recs = recommend_projects(
            student_level=student_level,
            studied_concepts=studied_concepts,
            lesson_id=lesson_id,
            unavailable_resources=unavailable_resources,
            completed_project_ids=completed_project_ids,
            interests=interests,
        )
        cross = find_cross_subject_projects(studied_concepts, graph=self.graph)
        return {
            "offline_mode": True,
            "gemini_called": False,
            "source": "local_project_mentor_engine",
            "recommendations": recs["recommendations"],
            "excluded_due_to_unavailable_resources": recs["excluded_due_to_unavailable_resources"],
            "cross_subject_projects": cross,
        }

    def start_project(
        self,
        project_id: str,
        *,
        language: str = "en",
        verified_pricing: dict[str, float] | None = None,
        student_level: str = "Beginner",
        available_resources: list[str] | None = None,
        unavailable_resources: list[str] | None = None,
        student_budget: float | None = None,
    ) -> dict[str, Any]:
        """Generate project plan, audit feasibility/safety, and return first-stage guidance."""
        plan = generate_project_plan(project_id, verified_pricing=verified_pricing)
        if not plan.get("found"):
            return plan
        audit = audit_project_feasibility(
            project_id=project_id,
            student_level=student_level,
            available_resources=available_resources,
            unavailable_resources=unavailable_resources,
            student_budget=student_budget,
            verified_pricing=verified_pricing,
            graph=self.graph,
        )
        first_guidance = guide_project_stage(
            project_id,
            stage_id="understand_problem",
            language=language,
            offline_mode=True,
        )
        return {
            "plan": plan,
            "feasibility_audit": audit,
            "initial_guidance": first_guidance,
        }

    def complete_and_evaluate(
        self,
        *,
        project_title: str,
        expected_concepts: list[str],
        verified_milestones: list[dict[str, Any]],
        student_reasoning: str | None,
        observed_result: str | None = None,
        troubleshooting_notes: str | None = None,
        challenges_encountered: list[str] | None = None,
        solutions_attempted: list[str] | None = None,
        final_reflection: str | None = None,
    ) -> dict[str, Any]:
        """Evaluate final project reasoning and build a verified portfolio entry."""
        eval_res = evaluate_project_reasoning(
            project_title=project_title,
            expected_concepts=expected_concepts,
            student_reasoning=student_reasoning,
            observed_result=observed_result,
            troubleshooting_notes=troubleshooting_notes,
        )
        portfolio = build_project_portfolio_entry(
            project_title=project_title,
            concepts_applied=expected_concepts,
            verified_milestones=verified_milestones,
            evaluation_result=eval_res,
            challenges_encountered=challenges_encountered,
            solutions_attempted=solutions_attempted,
            final_reflection=final_reflection,
        )
        return {
            "evaluation": eval_res,
            "portfolio_entry": portfolio,
        }
