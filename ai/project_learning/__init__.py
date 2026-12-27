"""VidyaSetu Round 7 AI Project-Based Learning & Innovation Engine."""

from ai.project_learning.concept_project_mapper import map_concepts_to_projects
from ai.project_learning.cross_subject_engine import find_cross_subject_projects
from ai.project_learning.engine import ProjectMentorEngine
from ai.project_learning.milestone_manager import (
    PROJECT_MILESTONES,
    verify_milestone_completion,
)
from ai.project_learning.portfolio_analyzer import build_project_portfolio_entry
from ai.project_learning.problem_solver_evaluator import evaluate_project_reasoning
from ai.project_learning.project_mentor import (
    guide_project_stage,
    troubleshoot_project_issue,
)
from ai.project_learning.project_planner import generate_project_plan
from ai.project_learning.project_recommender import recommend_projects

__all__ = [
    "PROJECT_MILESTONES",
    "ProjectMentorEngine",
    "build_project_portfolio_entry",
    "evaluate_project_reasoning",
    "find_cross_subject_projects",
    "generate_project_plan",
    "guide_project_stage",
    "map_concepts_to_projects",
    "recommend_projects",
    "troubleshoot_project_issue",
    "verify_milestone_completion",
]
