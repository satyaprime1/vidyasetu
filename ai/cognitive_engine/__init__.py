"""VidyaSetu Cognitive AI Engine package."""

from .concept_graph import (
    ConceptGraph,
    ConceptNode,
    VALID_RELATIONS,
    build_class8_curriculum_graph,
    extract_concepts_from_lessons,
)
from .engine import CognitiveAIEngine
from .intervention_evaluator import evaluate_intervention
from .learning_gap_predictor import predict_learning_gaps
from .recommendation_explainer import generate_explainable_recommendations
from .teaching_strategy_selector import TEACHING_STRATEGIES, select_teaching_strategy

__all__ = [
    "CognitiveAIEngine",
    "ConceptGraph",
    "ConceptNode",
    "TEACHING_STRATEGIES",
    "VALID_RELATIONS",
    "build_class8_curriculum_graph",
    "evaluate_intervention",
    "extract_concepts_from_lessons",
    "generate_explainable_recommendations",
    "predict_learning_gaps",
    "select_teaching_strategy",
]
