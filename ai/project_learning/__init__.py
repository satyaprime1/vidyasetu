"""VidyaSetu Round 7 AI Project-Based Learning & Innovation Engine."""

from ai.project_learning.budget_validator import validate_project_budget
from ai.project_learning.concept_project_mapper import (
    map_concepts_to_projects,
    validate_project_safety,
)
from ai.project_learning.context_manager import ProjectSessionContext
from ai.project_learning.cross_subject_engine import find_cross_subject_projects
from ai.project_learning.difficulty_evaluator import evaluate_project_difficulty
from ai.project_learning.engine import ProjectMentorEngine
from ai.project_learning.evaluation import evaluate_project_learning_system
from ai.project_learning.milestone_manager import (
    PROJECT_MILESTONES,
    verify_milestone_completion,
)
from ai.project_learning.portfolio_analyzer import build_project_portfolio_entry
from ai.project_learning.problem_solver_evaluator import evaluate_project_reasoning
from ai.project_learning.project_feasibility_auditor import audit_project_feasibility
from ai.project_learning.project_improvement_engine import suggest_project_improvements
from ai.project_learning.project_mentor import (
    guide_project_stage,
    troubleshoot_project_issue,
)
from ai.project_learning.project_planner import generate_project_plan
from ai.project_learning.project_recommender import recommend_projects
from ai.project_learning.project_safety_auditor import audit_project_safety
from ai.project_learning.resource_validator import validate_project_resources

__all__ = [
    "PROJECT_MILESTONES",
    "ProjectMentorEngine",
    "ProjectSessionContext",
    "audit_project_feasibility",
    "audit_project_safety",
    "build_project_portfolio_entry",
    "evaluate_project_difficulty",
    "evaluate_project_learning_system",
    "evaluate_project_reasoning",
    "find_cross_subject_projects",
    "generate_project_plan",
    "guide_project_stage",
    "map_concepts_to_projects",
    "recommend_projects",
    "suggest_project_improvements",
    "troubleshoot_project_issue",
    "validate_project_budget",
    "validate_project_resources",
    "validate_project_safety",
    "verify_milestone_completion",
]
