"""VidyaSetu Round 6 AI Exam Readiness & Smart Preparation Engine."""

from ai.exam_intelligence.coverage_engine import COVERAGE_STATUSES, analyze_syllabus_coverage
from ai.exam_intelligence.engine import ExamReadinessEngine
from ai.exam_intelligence.exam_blueprint import COGNITIVE_CATEGORIES, generate_exam_blueprint
from ai.exam_intelligence.exam_performance_analyzer import analyze_mock_exam_performance
from ai.exam_intelligence.exam_question_selector import (
    build_combined_local_question_pool,
    select_exam_questions,
)
from ai.exam_intelligence.mock_exam_generator import generate_mock_exam
from ai.exam_intelligence.preparation_planner import generate_preparation_plan
from ai.exam_intelligence.readiness_evaluator import (
    baseline_coverage_readiness,
    evaluate_exam_readiness,
)
from ai.exam_intelligence.readiness_explainer import explain_readiness_gaps
from ai.exam_intelligence.syllabus_analyzer import (
    DEFAULT_CLASS8_SCIENCE_SYLLABUS,
    analyze_syllabus,
)

__all__ = [
    "COGNITIVE_CATEGORIES",
    "COVERAGE_STATUSES",
    "DEFAULT_CLASS8_SCIENCE_SYLLABUS",
    "ExamReadinessEngine",
    "analyze_mock_exam_performance",
    "analyze_syllabus",
    "analyze_syllabus_coverage",
    "baseline_coverage_readiness",
    "build_combined_local_question_pool",
    "evaluate_exam_readiness",
    "explain_readiness_gaps",
    "generate_exam_blueprint",
    "generate_mock_exam",
    "generate_preparation_plan",
    "select_exam_questions",
]
