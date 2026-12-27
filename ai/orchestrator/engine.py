"""Unified AI Learning Journey Orchestrator for VidyaSetu Round 10."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.orchestrator.action_engine import select_next_best_action
from ai.orchestrator.conflict_resolver import build_decision_explanation, resolve_recommendation_conflicts
from ai.orchestrator.intervention_intelligence import evaluate_intervention_effectiveness
from ai.orchestrator.journey_memory import JourneyMemoryManager
from ai.orchestrator.journey_planner import (
    adapt_learning_journey,
    build_personal_learning_journey,
    plan_multi_goal_journey,
)
from ai.orchestrator.learner_state import UnifiedLearnerStateEngine
from ai.orchestrator.module_router import IntelligentModuleRouter


class LearningJourneyOrchestrator:
    """Coordinates all VidyaSetu AI capabilities into an offline-first personalised learning journey."""

    def __init__(
        self,
        *,
        graph: ConceptGraph | None = None,
        memory: JourneyMemoryManager | None = None,
    ) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.state_engine = UnifiedLearnerStateEngine(graph=self.graph)
        self.router = IntelligentModuleRouter(graph=self.graph)
        self.memory = memory or JourneyMemoryManager()

    def orchestrate(
        self,
        *,
        student_id: str = "student",
        goals: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        mock_exam_history: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        project_milestones: list[dict[str, Any]] | None = None,
        lab_results: list[dict[str, Any]] | None = None,
        what_if_results: list[dict[str, Any]] | None = None,
        oral_viva_summaries: list[dict[str, Any]] | None = None,
        teach_back_results: list[dict[str, Any]] | None = None,
        student_text: str | None = None,
        available_lessons: list[dict[str, Any]] | None = None,
        cached_materials: dict[str, Any] | None = None,
        preferences: dict[str, Any] | None = None,
        engine_recommendations: list[dict[str, Any]] | None = None,
        reference_time: datetime | str | None = None,
        offline_mode: bool = True,
        execute_module: bool = True,
    ) -> dict[str, Any]:
        """Run the complete Round 10 orchestration loop offline-first."""
        learner_state = self.state_engine.build_state(
            student_id=student_id,
            goals=goals,
            progress_records=progress_records,
            quiz_attempts=quiz_attempts,
            revision_history=revision_history,
            mock_exam_history=mock_exam_history,
            confidence_records=confidence_records,
            project_milestones=project_milestones,
            lab_results=lab_results,
            what_if_results=what_if_results,
            oral_viva_summaries=oral_viva_summaries,
            teach_back_results=teach_back_results,
            student_text=student_text,
            preferences=preferences,
            reference_time=reference_time,
            offline_mode=offline_mode,
        )

        # 1. Conflict resolution if multiple engines provided competing recommendations
        conflict_resolution = None
        if engine_recommendations:
            conflict_resolution = resolve_recommendation_conflicts(
                engine_recommendations,
                learner_state=learner_state,
                graph=self.graph,
            )

        # 2. Next-Best-Learning-Action selection
        nba = select_next_best_action(
            learner_state,
            graph=self.graph,
            available_lessons=available_lessons,
            previous_intervention_outcomes=self.memory.intervention_outcomes,
        )

        selected_action = nba["selected_action"]
        target_topic = nba["target_topic"]
        if conflict_resolution and not conflict_resolution["abstained"]:
            sel_rec = conflict_resolution["selected_recommendation"]
            if sel_rec and sel_rec.get("action"):
                selected_action = sel_rec["action"]
            if sel_rec and sel_rec.get("topic"):
                target_topic = sel_rec["topic"]

        # 3. Module routing (never calls online Gemini when offline_mode=True)
        lesson_ctx = (cached_materials or {}).get(target_topic or "", {})
        module_result = None
        if execute_module:
            module_result = self.router.route_and_execute(
                selected_action,
                topic=target_topic,
                learner_state=learner_state,
                context={
                    "student_text": student_text,
                    "lesson_content": lesson_ctx.get("content") if isinstance(lesson_ctx, dict) else None,
                    "lesson_id": lesson_ctx.get("lesson_id") if isinstance(lesson_ctx, dict) else None,
                },
                offline_mode=offline_mode,
                language=str((preferences or {}).get("language") or "en"),
                dedupe_key=student_id,
            )
        else:
            module_result = self.router.select_module(
                selected_action,
                context={"topic": target_topic},
                preferred_format=(preferences or {}).get("preferred_format"),
                offline_mode=offline_mode,
            )

        # 4. Personal Learning Journey & Multi-Goal Plan
        resumed = self.memory.resume_incomplete_journey(target_concept=target_topic)
        if resumed:
            journey = resumed["journey"]
        else:
            objective = (
                goals[0].get("title")
                if goals and isinstance(goals[0], dict) and goals[0].get("title")
                else f"Master {target_topic or 'Core Concepts'}"
            )
            journey = build_personal_learning_journey(
                objective=str(objective),
                target_concept=target_topic or "Electric Current",
                learner_state=learner_state,
                graph=self.graph,
                router=self.router,
                offline_mode=offline_mode,
            )
            self.memory.register_journey(journey)

        multi_goal_plan = plan_multi_goal_journey(goals or [], learner_state, graph=self.graph)

        # 5. Transparent Decision Explanation
        alt = nba["alternatives"][0] if nba.get("alternatives") else None
        explanation = build_decision_explanation(
            selected_action=selected_action,
            related_concept=target_topic,
            reasons=nba["reasons"],
            supporting_evidence=nba["supporting_evidence"],
            expected_outcome=f"Strengthen understanding and mastery of {target_topic or 'target concept'}.",
            confidence=min(0.95, max(0.3, nba["score"] / 100.0)),
            alternative_action=alt,
        )
        self.memory.record_recommendation({"action": selected_action, "topic": target_topic})

        unavailable_modules = self.router.get_unavailable_modules(offline_mode=offline_mode)
        queued_outcomes = (
            [{"type": "orchestration_decision", "student_id": student_id, "action": selected_action}]
            if offline_mode
            else []
        )

        return {
            "student_id": student_id,
            "offline_mode": offline_mode,
            "gemini_called": False,
            "decision_origin": "local_deterministic_orchestrator" if offline_mode else "hybrid_orchestrator",
            "unavailable_modules": unavailable_modules,
            "queued_outcomes": queued_outcomes,
            "learner_state": learner_state,
            "next_best_action": nba,
            "conflict_resolution": conflict_resolution,
            "module_routing": module_result,
            "learning_journey": journey,
            "resumed_journey": bool(resumed),
            "multi_goal_plan": multi_goal_plan,
            "decision_explanation": explanation,
        }

    def evaluate_and_adapt(
        self,
        *,
        journey: dict[str, Any],
        topic: str,
        selected_intervention: str,
        activity_completed: bool,
        initial_assessment: dict[str, Any] | None = None,
        subsequent_assessment: dict[str, Any] | None = None,
        retention_outcome: dict[str, Any] | None = None,
        remaining_gaps: list[str] | None = None,
    ) -> dict[str, Any]:
        """Evaluate intervention effectiveness and adapt the learning journey."""
        effectiveness = evaluate_intervention_effectiveness(
            topic=topic,
            selected_intervention=selected_intervention,
            activity_completed=activity_completed,
            initial_assessment=initial_assessment,
            subsequent_assessment=subsequent_assessment,
            retention_outcome=retention_outcome,
            remaining_gaps=remaining_gaps,
        )
        self.memory.record_intervention_outcome(
            {"action": selected_intervention, "topic": topic, "classification": effectiveness["classification"]}
        )
        sub_pct = effectiveness.get("subsequent_percent")
        adapted_journey = (
            adapt_learning_journey(
                journey,
                latest_score_percent=float(sub_pct),
                struggling=(effectiveness["classification"] == "ineffective"),
            )
            if isinstance(sub_pct, (int, float))
            else journey
        )
        return {
            "effectiveness": effectiveness,
            "updated_journey": adapted_journey,
        }
