"""Unified orchestrator for the VidyaSetu Longitudinal Learning & Retention Intelligence Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.retention_engine.active_recall_engine import generate_active_recall_set
from ai.retention_engine.learning_priority_engine import rank_learning_priorities
from ai.retention_engine.longitudinal_analyzer import analyze_longitudinal_history
from ai.retention_engine.prerequisite_revision import plan_prerequisite_aware_revision
from ai.retention_engine.retention_predictor import predict_retention_for_profile
from ai.retention_engine.revision_scheduler import generate_revision_schedule
from ai.retention_engine.revision_strategy_selector import select_revision_strategy


class RetentionIntelligenceEngine:
    """Offline-first longitudinal learning and retention intelligence pipeline."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()

    def run(
        self,
        *,
        quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        intervention_history: list[dict[str, Any]] | None = None,
        existing_pending_topics: list[str] | None = None,
        difficulty_map: dict[str, str] | None = None,
        preferred_language: str = "en",
        reference_time: datetime | str | None = None,
        offline_mode: bool = True,
        max_schedule_items: int = 5,
        max_priority_actions: int = 3,
        include_active_recall: bool = True,
    ) -> dict[str, Any]:
        """Execute the full longitudinal retention pipeline without calling Gemini."""
        longitudinal_profile = analyze_longitudinal_history(
            quiz_attempts=quiz_attempts,
            revision_history=revision_history,
            progress_records=progress_records,
            intervention_history=intervention_history,
            reference_time=reference_time,
        )

        retention_predictions = predict_retention_for_profile(
            longitudinal_profile,
            difficulty_map=difficulty_map,
        )
        pred_by_topic = {
            p["topic"]: p for p in retention_predictions.get("predictions", [])
        }

        revision_schedule = generate_revision_schedule(
            longitudinal_profile,
            retention_predictions,
            existing_pending_topics=existing_pending_topics,
            reference_time=reference_time,
            max_items=max_schedule_items,
        )

        prerequisite_plans: dict[str, dict[str, Any]] = {}
        revision_strategies: dict[str, dict[str, Any]] = {}
        for cp in longitudinal_profile.get("concept_profiles", []):
            topic = cp["topic"]
            p_plan = plan_prerequisite_aware_revision(
                topic,
                longitudinal_profile,
                graph=self.graph,
            )
            prerequisite_plans[topic] = p_plan
            revision_strategies[topic] = select_revision_strategy(
                cp,
                retention_prediction=pred_by_topic.get(topic),
                prerequisite_plan=p_plan,
                preferred_language=preferred_language,
            )

        incomplete_lessons = longitudinal_profile.get("base_learner_profile", {}).get(
            "incomplete_lessons", []
        )
        priorities = rank_learning_priorities(
            revision_schedule=revision_schedule,
            prerequisite_plans=prerequisite_plans,
            incomplete_lessons=incomplete_lessons,
            max_actions=max_priority_actions,
        )

        active_recall_activity = None
        if include_active_recall and priorities["recommended_actions"]:
            top_target = priorities["recommended_actions"][0]["target"]
            active_recall_activity = generate_active_recall_set(
                top_target,
                difficulty=(difficulty_map or {}).get(top_target, "medium"),
                limit=3,
                assessment_mode=True,
            )

        return {
            "offline_mode": offline_mode,
            "gemini_called": False,
            "source": "local_retention_engine",
            "longitudinal_profile": longitudinal_profile,
            "retention_predictions": retention_predictions,
            "revision_schedule": revision_schedule,
            "prerequisite_plans": prerequisite_plans,
            "revision_strategies": revision_strategies,
            "learning_priorities": priorities,
            "active_recall_activity": active_recall_activity,
        }
