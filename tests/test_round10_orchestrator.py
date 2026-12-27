"""Unit, integration, and benchmark tests for Round 10 AI Learning Journey Orchestrator (Phases 2-15)."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from ai.orchestrator import (
    DecisionPolicy,
    IntelligentModuleRouter,
    JourneyMemoryManager,
    LearningJourneyOrchestrator,
    MODULE_CAPABILITIES,
    UnifiedLearnerStateEngine,
    adapt_learning_journey,
    build_decision_explanation,
    build_personal_learning_journey,
    evaluate_intervention_effectiveness,
    plan_multi_goal_journey,
    resolve_recommendation_conflicts,
    select_next_best_action,
    validate_journey_completion,
)
from ai.orchestrator.benchmark import run_orchestrator_benchmark


class TestRound10Orchestrator(unittest.TestCase):
    def test_feature_a_unified_learner_state_evidence_and_conflicts(self) -> None:
        engine = UnifiedLearnerStateEngine()
        now = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)
        old_ts = (now - timedelta(days=45)).isoformat()
        new_ts = (now - timedelta(days=1)).isoformat()

        dup_attempt = {"topic": "Electric Current", "score": 1, "total_questions": 5, "timestamp": new_ts}
        state = engine.build_state(
            student_id="stu-1",
            goals=[{"goal_id": "g1", "title": "Master Electricity", "topic": "Electric Current", "importance": 5}],
            progress_records=[
                {"lesson_id": "PHY_ELEC", "status": "in_progress", "timestamp": old_ts},
                {"lesson_id": "PHY_ELEC", "status": "completed", "timestamp": new_ts},
            ],
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 4, "total_questions": 5, "timestamp": old_ts},
                dup_attempt,
                dict(dup_attempt),  # Exact duplicate should be removed
            ],
            preferences={"language": "en", "preferred_format": "visual"},
            reference_time=now,
            offline_mode=True,
        )

        self.assertEqual(state["completed_lessons"], ["PHY_ELEC"])
        self.assertIn("Electric Charge", state["data_quality"]["outdated_topics"])
        self.assertEqual(len(state["data_quality"]["conflicts_resolved"]), 1)
        self.assertEqual(state["data_quality"]["duplicate_records_removed"], 1)
        self.assertFalse(state["state_cache_hit"])
        self.assertIn("Topics tracked", state["state_summary"])
        self.assertFalse(state["gemini_called"])

        # Student-isolated cache hit
        cached = engine.build_state(
            student_id="stu-1",
            goals=[{"goal_id": "g1", "title": "Master Electricity", "topic": "Electric Current", "importance": 5}],
            progress_records=[
                {"lesson_id": "PHY_ELEC", "status": "in_progress", "timestamp": old_ts},
                {"lesson_id": "PHY_ELEC", "status": "completed", "timestamp": new_ts},
            ],
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 4, "total_questions": 5, "timestamp": old_ts},
                dup_attempt,
                dict(dup_attempt),
            ],
            preferences={"language": "en", "preferred_format": "visual"},
            reference_time=now,
            offline_mode=True,
        )
        self.assertTrue(cached["state_cache_hit"])

    def test_feature_b_next_best_action_policy_and_insufficient_evidence(self) -> None:
        state_engine = UnifiedLearnerStateEngine()
        empty_state = state_engine.build_state(student_id="empty", offline_mode=True)
        insuff = select_next_best_action(empty_state, require_evidence_when_empty=True)
        self.assertEqual(insuff["selected_action"], "INSUFFICIENT_EVIDENCE")

        state = state_engine.build_state(
            quiz_attempts=[{"topic": "Force and Pressure", "score": 2, "total_questions": 5}],
            student_text="pressure = force * area",
            offline_mode=True,
        )
        nba = select_next_best_action(state, policy=DecisionPolicy(misconception_base_score=95.0))
        self.assertEqual(nba["selected_action"], "CORRECT_MISCONCEPTION")
        self.assertEqual(nba["target_topic"], "Force and Pressure")

        nba_penalized = select_next_best_action(
            state,
            previous_intervention_outcomes=[
                {"action": "CORRECT_MISCONCEPTION", "topic": "Force and Pressure", "classification": "NOT_EFFECTIVE"}
            ],
        )
        self.assertLess(nba_penalized["all_candidates"][0]["score"], nba["score"])

    def test_feature_c_module_router_registry_validation_and_fallback(self) -> None:
        self.assertIn("virtual_lab", MODULE_CAPABILITIES)
        self.assertTrue(all(cap.timeout_seconds > 0 for cap in MODULE_CAPABILITIES.values()))

        router = IntelligentModuleRouter()
        self.assertIn("gemini_online_tutor", router.get_unavailable_modules(offline_mode=True))

        res1 = router.route_and_execute(
            "COMPLETE_VIRTUAL_EXPERIMENT",
            topic="Electric Current",
            offline_mode=True,
            dedupe_key="s1",
        )
        self.assertTrue(res1["ok"])
        self.assertEqual(res1["selected_module"], "virtual_lab")
        self.assertFalse(res1["deduplicated"])
        self.assertIn("latency_ms", res1)

        res2 = router.route_and_execute(
            "COMPLETE_VIRTUAL_EXPERIMENT",
            topic="Electric Current",
            offline_mode=True,
            dedupe_key="s1",
        )
        self.assertTrue(res2["deduplicated"])

        # Invalid module output triggers deterministic fallback
        def _invalid_output_runner(_mid: str, _ctx: dict) -> dict:
            return {}

        fallback_res = router.route_and_execute(
            "CONTINUE_PROJECT",
            topic="Electric Current",
            offline_mode=True,
            dedupe_key="s2",
            custom_runner=_invalid_output_runner,
        )
        self.assertTrue(fallback_res["ok"])
        self.assertTrue(fallback_res["fallback_used"])
        self.assertEqual(fallback_res["selected_module"], "tutor_misconception")

    def test_feature_d_and_f_personal_journey_multi_goal_and_workload(self) -> None:
        state = UnifiedLearnerStateEngine().build_state(
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 5, "total_questions": 5},
                {"topic": "Electric Charge", "score": 5, "total_questions": 5},
                {"topic": "Electric Current", "score": 2, "total_questions": 5},
            ],
            offline_mode=True,
        )
        journey = build_personal_learning_journey(
            objective="Understand electricity",
            target_concept="Electric Current",
            learner_state=state,
            offline_mode=True,
        )
        actions = [a["action"] for a in journey["activities"]]
        self.assertNotIn("REVISE_PREVIOUS_TOPIC", actions)
        self.assertIn("REEXPLAIN_CONCEPT", actions)
        self.assertIn("COMPLETE_VIRTUAL_EXPERIMENT", actions)
        self.assertFalse(journey["goals_modified_without_consent"])

        comp_check = validate_journey_completion(journey)
        self.assertFalse(comp_check["is_complete"])

        adapted = adapt_learning_journey(journey, latest_score_percent=45.0, struggling=True)
        self.assertGreater(len(adapted["activities"]), len(journey["activities"]))
        self.assertIn("45.0%", adapted["adaptation_explanation"])

        multi = plan_multi_goal_journey(
            [
                {"goal_id": "g1", "title": "Electricity Chapter", "topic": "Electric Current", "importance": 5, "estimated_minutes": 25},
                {"goal_id": "g2", "title": "Exam Prep", "type": "exam", "importance": 4, "estimated_minutes": 30},
                {"goal_id": "g3", "title": "Duplicate Electricity", "topic": "Electric Current", "importance": 2, "estimated_minutes": 15},
            ],
            state,
            daily_study_minutes=30,
        )
        self.assertEqual(multi["status"], "planned")
        self.assertEqual(len(multi["goal_conflicts"]), 1)
        self.assertIsNotNone(multi["workload_summary"])
        self.assertEqual(multi["workload_summary"]["scheduled_today"], ["g1"])
        self.assertTrue(multi["student_controllable"])

    def test_feature_e_intervention_effectiveness_five_tier(self) -> None:
        eff = evaluate_intervention_effectiveness(
            topic="Electric Current",
            selected_intervention="REEXPLAIN_CONCEPT",
            selected_module="tutor_misconception",
            activity_completed=True,
            initial_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 2, "total_questions": 5},
            subsequent_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 4, "total_questions": 5},
        )
        self.assertEqual(eff["classification"], "EFFECTIVE")
        self.assertTrue(eff["reliable_for_policy_update"])
        self.assertFalse(eff["causation_claimed"])

        partial = evaluate_intervention_effectiveness(
            topic="Electric Current",
            selected_intervention="REEXPLAIN_CONCEPT",
            activity_completed=True,
            initial_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 2, "total_questions": 5},
            subsequent_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 3, "total_questions": 5},
            remaining_gaps=["numericals"],
        )
        self.assertEqual(partial["classification"], "PARTIALLY_EFFECTIVE")

        not_eff = evaluate_intervention_effectiveness(
            topic="Electric Current",
            selected_intervention="REEXPLAIN_CONCEPT",
            activity_completed=True,
            initial_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 3, "total_questions": 5},
            subsequent_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 2, "total_questions": 5},
        )
        self.assertEqual(not_eff["classification"], "NOT_EFFECTIVE")

        incomp = evaluate_intervention_effectiveness(
            topic="Electric Current",
            selected_intervention="REEXPLAIN_CONCEPT",
            activity_completed=True,
            initial_assessment={"topic": "Electric Current", "assessment_type": "quiz", "score": 2, "total_questions": 5},
            subsequent_assessment={"topic": "Fractions", "assessment_type": "mock_exam", "score": 4, "total_questions": 5},
        )
        self.assertEqual(incomp["classification"], "INCONCLUSIVE")
        self.assertFalse(incomp["reliable_for_policy_update"])

        insuff = evaluate_intervention_effectiveness(
            topic="Electric Current",
            selected_intervention="REEXPLAIN_CONCEPT",
            activity_completed=False,
        )
        self.assertEqual(insuff["classification"], "INSUFFICIENT_EVIDENCE")

    def test_feature_g_and_j_conflict_resolution_and_bilingual_explainability(self) -> None:
        res = resolve_recommendation_conflicts(
            [
                {"engine": "retention", "action": "REVISE_PREVIOUS_TOPIC", "topic": "Electric Charge", "confidence": 0.85, "evidence": ["forgetting_risk:high"]},
                {"engine": "exam", "action": "ATTEMPT_MOCK_EXAM", "topic": "Electric Current", "confidence": 0.75, "evidence": ["exam_soon"]},
                {"engine": "competency", "action": "COMPLETE_ORAL_ASSESSMENT", "topic": "Electric Current", "insufficient_evidence": True, "evidence": []},
            ]
        )
        self.assertEqual(res["status"], "resolved")
        self.assertEqual(res["selected_recommendation"]["action"], "REVISE_PREVIOUS_TOPIC")
        self.assertEqual(len(res["alternative_recommendations"]), 2)

        expl_te = build_decision_explanation(
            selected_action="REVISE_PREVIOUS_TOPIC",
            related_concept="Electric Current",
            reasons=["Difficulty applying concept."],
            supporting_evidence=["Two recent application questions incorrect."],
            evidence_timestamps={"Electric Current": "2026-12-26T10:00:00+00:00"},
            expected_outcome="Improve practical application.",
            confidence=0.82,
            language="te",
        )
        self.assertEqual(expl_te["uncertainty"], "low_uncertainty")
        self.assertIn("సూచించిన", expl_te["student_summary"])
        self.assertEqual(expl_te["evidence_timestamp"], "2026-12-26T10:00:00+00:00")

    def test_feature_h_and_i_memory_offline_and_benchmark(self) -> None:
        memory = JourneyMemoryManager()
        orch = LearningJourneyOrchestrator(memory=memory)

        out1 = orch.orchestrate(
            student_id="stu-offline",
            goals=[{"goal_id": "g1", "title": "Understand Electricity", "topic": "Electric Current", "importance": 5}],
            quiz_attempts=[{"topic": "Electric Current", "score": 1, "total_questions": 5}],
            offline_mode=True,
        )
        self.assertTrue(out1["offline_mode"])
        self.assertFalse(out1["gemini_called"])
        self.assertIn("gemini_online_tutor", out1["unavailable_modules"])
        self.assertGreater(out1["latency_ms"], 0.0)
        self.assertFalse(out1["resumed_journey"])

        out2 = orch.orchestrate(
            student_id="stu-offline",
            goals=[{"goal_id": "g1", "title": "Understand Electricity", "topic": "Electric Current", "importance": 5}],
            quiz_attempts=[{"topic": "Electric Current", "score": 1, "total_questions": 5}],
            offline_mode=True,
        )
        self.assertTrue(out2["resumed_journey"])
        self.assertEqual(len(memory.journeys), 1)

        bench = run_orchestrator_benchmark()
        self.assertEqual(bench["scenario_count"], 7)
        self.assertEqual(bench["gemini_calls"], 0)
        self.assertEqual(bench["orchestrator_accuracy"], 1.0)
        self.assertGreater(bench["orchestrator_accuracy"], bench["static_baseline_accuracy"])
        self.assertTrue(bench["repeat_state_cache_hit"])

    def test_round9_router_integrations_and_groq_service(self) -> None:
        from types import SimpleNamespace
        from ai.config import AIConfig
        from ai.groq_service import GroqService

        router = IntelligentModuleRouter()

        collab = router.route_and_execute(
            "COLLABORATIVE_LEARNING",
            topic="Electric Current",
            context={
                "student_records": [
                    {"student_id": "s1", "competencies": {"conceptual": 80, "practical": 50}},
                    {"student_id": "s2", "competencies": {"conceptual": 55, "practical": 85}},
                ]
            },
            offline_mode=True,
            dedupe_key="collab-1",
        )
        self.assertTrue(collab["ok"])
        self.assertEqual(collab["selected_module"], "collaborative_learning")
        self.assertTrue(collab["output"]["ok"])

        debate = router.route_and_execute(
            "SOCRATIC_DEBATE",
            topic="Electric Current",
            context={"student_argument": "Current flows in a closed circuit because battery voltage pushes charges."},
            offline_mode=True,
            dedupe_key="debate-1",
        )
        self.assertTrue(debate["ok"])
        self.assertEqual(debate["selected_module"], "socratic_debate")
        self.assertIsNotNone(debate["output"]["turn_result"])

        paper = router.route_and_execute(
            "ANALYZE_QUESTION_PAPER",
            topic="Electricity",
            context={"paper_text": "1. Define electric current and state its SI unit. (2 marks)"},
            offline_mode=True,
            dedupe_key="paper-1",
        )
        self.assertTrue(paper["ok"])
        self.assertEqual(paper["selected_module"], "question_paper_parser")
        self.assertGreaterEqual(len(paper["output"]["questions"]), 1)

        # GroqService offline guard & mock client
        cfg = AIConfig(api_key=None, groq_api_key="test-groq-key")
        self.assertTrue(cfg.is_groq_configured())
        offline_groq = GroqService(config=cfg).generate(
            system_instruction="sys", user_prompt="hi", offline_mode=True
        )
        self.assertFalse(offline_groq.ok)
        self.assertEqual(offline_groq.error_code, "OFFLINE_MODE")

        fake_client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **_: SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content="Groq test reply"))]
                    )
                )
            )
        )
        online_groq = GroqService(config=cfg, client=fake_client).generate(
            system_instruction="sys", user_prompt="hi", offline_mode=False
        )
        self.assertTrue(online_groq.ok)
        self.assertEqual(online_groq.text, "Groq test reply")


if __name__ == "__main__":
    unittest.main()
