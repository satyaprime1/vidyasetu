"""VidyaSetu Cognitive AI Engine orchestrating graph, gaps, strategy, and evaluation."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.cognitive_engine.intervention_evaluator import evaluate_intervention
from ai.cognitive_engine.learning_gap_predictor import predict_learning_gaps
from ai.cognitive_engine.recommendation_explainer import generate_explainable_recommendations
from ai.cognitive_engine.teaching_strategy_selector import select_teaching_strategy
from ai.grounding.source_attribution import ground_answer_in_lesson
from ai.profiling.learner_profile import build_learner_profile
from ai.tutor.guided_learning_engine import GuidedLearningEngine

_STRATEGY_TO_ADAPTATION = {
    "SIMPLE_EXPLANATION": ("simplify", False),
    "STEP_BY_STEP_TEACHING": ("smaller_steps", True),
    "REAL_WORLD_EXAMPLE": ("another_example", False),
    "ANALOGY_BASED_EXPLANATION": ("different_approach", True),
    "SOCRATIC_QUESTIONING": ("smaller_steps", False),
    "VISUAL_DESCRIPTION": ("different_approach", False),
    "TARGETED_PRACTICE": ("simplify", False),
    "REVISION_MODE": ("simplify", True),
}


class CognitiveAIEngine:
    """Connects Knowledge Graph, Learner State, Gap Prediction, Strategy, Intervention, and Evaluation."""

    def __init__(
        self,
        concept_graph: ConceptGraph | None = None,
        tutor: GuidedLearningEngine | None = None,
    ) -> None:
        self.concept_graph = concept_graph or build_class8_curriculum_graph()
        self.tutor = tutor or GuidedLearningEngine()

    def analyse_student_state(
        self,
        *,
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        profile = build_learner_profile(progress_records, quiz_attempts)
        gaps = predict_learning_gaps(
            concept_graph=self.concept_graph,
            topic_profiles=profile["topic_profiles"],
        )
        recommendations = generate_explainable_recommendations(
            concept_graph=self.concept_graph,
            topic_profiles=profile["topic_profiles"],
            gap_predictions=gaps,
        )
        return {
            "learner_profile": profile,
            "gap_predictions": gaps,
            "explainable_recommendations": recommendations,
        }

    def deliver_intervention(
        self,
        *,
        concept: str,
        question: str,
        language: str = "te",
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
        lesson_content: str | None = None,
        is_online: bool = True,
        downloaded_lessons: list[dict[str, Any]] | None = None,
        previous_outcome: str | None = None,
    ) -> dict[str, Any]:
        state = self.analyse_student_state(
            progress_records=progress_records,
            quiz_attempts=quiz_attempts,
        )
        profile_map = {tp["topic"]: tp for tp in state["learner_profile"]["topic_profiles"]}
        gap_map = {g["concept"]: g for g in state["gap_predictions"]}

        tp = profile_map.get(concept, {})
        gap = gap_map.get(concept, {})
        node = self.concept_graph.nodes.get(concept)

        strat_info = select_teaching_strategy(
            mastery_status=str(tp.get("status") or "insufficient_data"),
            error_count=int(tp.get("misses", 0)),
            complexity=node.complexity if node else "medium",
            has_learning_gap=bool(gap.get("weak_prerequisites")),
            previous_outcome=previous_outcome,
        )
        adapt_strat, struggling = _STRATEGY_TO_ADAPTATION[strat_info["strategy"]]

        tutor_response = self.tutor.guide(
            question=question,
            language=language,
            socratic_mode=(strat_info["strategy"] == "SOCRATIC_QUESTIONING"),
            student_struggling=struggling,
            adaptation_strategy=adapt_strat,
            lesson_id=node.lesson_id if node else None,
            lesson_content=lesson_content,
            subject=node.subject if node else None,
            is_online=is_online,
            downloaded_lessons=downloaded_lessons,
        )

        grounding_lesson = None
        if downloaded_lessons and node and node.lesson_id:
            grounding_lesson = next(
                (l for l in downloaded_lessons if isinstance(l, dict) and l.get("id") == node.lesson_id),
                None,
            )
        if grounding_lesson is None and lesson_content:
            grounding_lesson = {
                "id": node.lesson_id if node else "active-lesson",
                "title": concept,
                "subject": node.subject if node else "General",
                "summary": lesson_content,
                "content": {"sections": []},
            }

        grounding = ground_answer_in_lesson(
            question=question,
            response_text=str(tutor_response.get("response") or ""),
            lesson=grounding_lesson,
            language=language,
        )

        return {
            "concept": concept,
            "selected_strategy": strat_info,
            "tutor_response": tutor_response,
            "grounding": grounding,
            "gap_prediction": gap,
            "explainable_recommendations": state["explainable_recommendations"],
        }

    def evaluate_outcome(
        self,
        *,
        topic: str,
        strategy_used: str,
        initial_score: int,
        initial_total: int,
        final_score: int,
        final_total: int,
        corrected_misconceptions: list[str] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        evaluation = evaluate_intervention(
            topic=topic,
            strategy_used=strategy_used,
            initial_score=initial_score,
            initial_total=initial_total,
            final_score=final_score,
            final_total=final_total,
            corrected_misconceptions=corrected_misconceptions,
        )
        updated_attempts = list(quiz_attempts or []) + [
            {"topic": topic, "score": final_score, "total_questions": final_total}
        ]
        updated_state = self.analyse_student_state(
            progress_records=progress_records,
            quiz_attempts=updated_attempts,
        )
        return {
            **evaluation,
            "updated_knowledge_state": updated_state,
        }
