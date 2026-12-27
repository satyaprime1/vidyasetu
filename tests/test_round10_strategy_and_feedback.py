"""Tests for Round 10 Strategy Simulator, Feasibility Auditor, Correction Memory, Drift Monitor & Resource Prioritizer."""

from __future__ import annotations

import unittest

from ai.feedback_intelligence import CorrectionMemoryStore
from ai.learning_strategy import (
    audit_learning_plan_feasibility,
    optimize_learning_schedule,
    select_preferred_strategy,
    simulate_learning_strategies,
)
from ai.model_monitoring import evaluate_model_drift_and_regression
from ai.orchestrator import UnifiedLearnerStateEngine
from ai.resource_optimization import prioritize_offline_resources


class TestRound10StrategyAndFeedback(unittest.TestCase):
    def test_strategy_simulation_and_selection(self) -> None:
        state = UnifiedLearnerStateEngine().build_state(
            quiz_attempts=[
                {"topic": "Electric Current", "score": 2, "total_questions": 5},
                {"topic": "Electric Current", "score": 2, "total_questions": 5},
            ],
            offline_mode=True,
        )
        # Missing study-time information handled cleanly
        sim_no_time = simulate_learning_strategies(
            goal_title="Science Exam Prep",
            target_concepts=["Electric Current"],
            learner_state=state,
            available_study_minutes=None,
        )
        self.assertEqual(len(sim_no_time["plans"]), 3)
        self.assertIsNone(sim_no_time["plans"][0]["workload"]["available_study_minutes"])
        self.assertIn("Electric Charge", sim_no_time["plans"][0]["missing_prerequisites"])
        self.assertFalse(sim_no_time["plans"][0]["score_prediction_fabricated"])

        # Tight study-time recommends Revision-Focused PLAN_A
        sim_tight = simulate_learning_strategies(
            goal_title="Science Exam Prep",
            target_concepts=["Electric Current"],
            learner_state=state,
            available_study_minutes=65,
        )
        self.assertEqual(sim_tight["recommended_default"], "PLAN_A")
        chosen = select_preferred_strategy(sim_tight, "PLAN_B")
        self.assertTrue(chosen["selected"])
        self.assertEqual(chosen["plan_id"], "PLAN_B")

    def test_plan_feasibility_auditor_and_optimizer(self) -> None:
        state = UnifiedLearnerStateEngine().build_state(
            quiz_attempts=[{"topic": "Electric Current", "score": 1, "total_questions": 5}],
            offline_mode=True,
        )
        bad_plan = [
            {"action": "STUDY_NEW_CONCEPT", "concept": "Electric Current", "estimated_minutes": 30},
            {"action": "REVISE_PREVIOUS_TOPIC", "concept": "Electric Current", "estimated_minutes": 20},
            {"action": "REVISE_PREVIOUS_TOPIC", "concept": "Electric Current", "estimated_minutes": 20},
            {"action": "PRACTISE_WEAK_TOPIC", "concept": "Electric Current", "status": "completed", "estimated_minutes": 20},
        ]
        audit = audit_learning_plan_feasibility(
            bad_plan,
            learner_state=state,
            target_objectives=["Electric Current", "Voltage"],
            available_study_minutes=50,
        )
        self.assertFalse(audit["feasible"])
        self.assertTrue(audit["overloaded"])
        self.assertTrue(len(audit["missing_prerequisite_issues"]) >= 1)
        self.assertEqual(len(audit["duplicate_revisions"]), 1)
        self.assertEqual(len(audit["already_completed_activities"]), 1)
        self.assertIn("Voltage", audit["uncovered_objectives"])

        opt = optimize_learning_schedule(
            bad_plan,
            learner_state=state,
            target_objectives=["Electric Current", "Voltage"],
            available_study_minutes=50,
        )
        self.assertTrue(opt["goals_preserved"])
        self.assertTrue(opt["audit_after"]["feasible"])
        self.assertTrue(len(opt["changes_explained"]) >= 2)

    def test_correction_memory_validation_versions_and_trust(self) -> None:
        store = CorrectionMemoryStore()
        # Unreviewed pending correction must NOT be retrieved as trusted
        sub1 = store.submit_correction(
            original_output="Animal cells have cell walls.",
            lesson_ref="BIO001",
            concept_ref="Cell Structure",
            identified_error="Incorrectly claimed animal cells have cell walls",
            corrected_explanation="Only plant cells have a rigid cell wall; animal cells have a cell membrane.",
            reviewer_ref="teacher-anita",
            review_status="pending",
        )
        self.assertTrue(sub1["stored"])
        self.assertEqual(store.retrieve_approved_corrections(concept_ref="Cell Structure"), [])

        # Duplicate rejected
        dup = store.submit_correction(
            original_output="Animal cells have cell walls.",
            lesson_ref="BIO001",
            concept_ref="Cell Structure",
            identified_error="Incorrectly claimed animal cells have cell walls",
            corrected_explanation="Only plant cells have a rigid cell wall; animal cells have a cell membrane.",
            reviewer_ref="teacher-anita",
            review_status="pending",
        )
        self.assertFalse(dup["stored"])
        self.assertTrue(dup["duplicate_detected"])

        # Approve v1, then submit approved v2 -> only v2 returned when latest_only=True
        cid1 = sub1["record"]["correction_id"]
        store.update_review_status(cid1, new_status="approved", reviewer_ref="reviewer-ravi")
        self.assertEqual(len(store.retrieve_approved_corrections(concept_ref="Cell Structure")), 1)

        sub2 = store.submit_correction(
            original_output="Animal cells have cell walls.",
            lesson_ref="BIO001",
            concept_ref="Cell Structure",
            identified_error="Incorrectly claimed animal cells have cell walls",
            corrected_explanation="Plant cells have a rigid cell wall; animal cells have only a flexible cell membrane.",
            reviewer_ref="reviewer-ravi",
            review_status="approved",
            prompt_version="v2",
        )
        self.assertEqual(sub2["record"]["version"], 2)
        latest = store.retrieve_approved_corrections(concept_ref="Cell Structure", latest_only=True)
        self.assertEqual(len(latest), 1)
        self.assertEqual(latest[0]["version"], 2)

        # Orchestrator surfaces approved corrections for target topic
        from ai.orchestrator import LearningJourneyOrchestrator
        orch = LearningJourneyOrchestrator(correction_memory=store)
        out = orch.orchestrate(
            student_id="stu-corr",
            goals=[{"goal_id": "g1", "topic": "Cell Structure", "importance": 5}],
            offline_mode=True,
        )
        self.assertEqual(len(out["approved_corrections"]), 1)
        self.assertEqual(out["approved_corrections"][0]["concept_ref"], "Cell Structure")

    def test_model_drift_and_regression_monitor(self) -> None:
        baseline = {
            "factual_accuracy": 1.0,
            "structured_validity_rate": 1.0,
            "telugu_quality_score": 0.9,
            "retrieval_relevance": 0.9,
            "marking_consistency": 0.95,
        }
        good_cases = [
            {
                "case_id": "c1",
                "output_text": "Electric current is the flow of electric charge in a closed circuit.",
                "expected_key_terms": ["electric current", "charge", "circuit"],
                "structured_valid": True,
                "language": "en",
                "latency_ms": 40.0,
                "tokens_used": 25,
            },
            {
                "case_id": "c2",
                "output_text": "విద్యుత్ ప్రవాహం అంటే మూసిన వలయంలో విద్యుత్ ఆవేశం ప్రవహించడం.",
                "expected_key_terms": ["విద్యుత్ ప్రవాహం"],
                "expected_telugu_terms": ["విద్యుత్ ప్రవాహం"],
                "structured_valid": True,
                "language": "te",
                "latency_ms": 50.0,
                "tokens_used": 30,
            },
        ]
        ok_res = evaluate_model_drift_and_regression(benchmark_cases=good_cases, baseline_metrics=baseline)
        self.assertFalse(ok_res["regression_detected"])

        degraded_cases = [
            {
                "case_id": "c1",
                "output_text": "This is a very long confident answer without the actual key concepts.",
                "expected_key_terms": ["electric current", "charge", "circuit"],
                "structured_valid": False,
                "language": "en",
                "latency_ms": 650.0,
            },
            {
                "case_id": "c2",
                "output_text": "English only response instead of Telugu",
                "expected_key_terms": ["విద్యుత్ ప్రవాహం"],
                "structured_valid": True,
                "language": "te",
                "latency_ms": 600.0,
            },
        ]
        bad_res = evaluate_model_drift_and_regression(
            benchmark_cases=degraded_cases,
            baseline_metrics=baseline,
            max_latency_ms=500.0,
        )
        self.assertTrue(bad_res["regression_detected"])
        self.assertTrue(len(bad_res["regressions"]) >= 3)

        # Numeric mismatch check catches altered values even when keywords match
        num_res = evaluate_model_drift_and_regression(
            benchmark_cases=[
                {
                    "case_id": "num1",
                    "output_text": "Electric current is 5 A when voltage is 10 V.",
                    "expected_key_terms": ["electric current", "voltage"],
                    "source_numbers": ["2 A", "10 V"],
                    "structured_valid": True,
                }
            ],
            baseline_metrics={"factual_accuracy": 1.0},
        )
        self.assertTrue(num_res["regression_detected"])
        self.assertEqual(num_res["current_metrics"]["factual_accuracy"], 0.0)

    def test_offline_resource_prioritisation(self) -> None:
        state = UnifiedLearnerStateEngine().build_state(
            goals=[{"goal_id": "g1", "topic": "Voltage", "importance": 5}],
            quiz_attempts=[
                {"topic": "Electric Current", "score": 1, "total_questions": 5},
                {"topic": "Electric Charge", "score": 5, "total_questions": 5},
            ],
            offline_mode=True,
        )
        resources = [
            {"resource_id": "RES_CHARGE", "title": "Electric Charge Notes", "topic": "Electric Charge"},
            {"resource_id": "RES_CURR", "title": "Electric Current Notes", "topic": "Electric Current"},
            {"resource_id": "RES_CURR", "title": "Duplicate Current Notes", "topic": "Electric Current"},
        ]
        manifest = prioritize_offline_resources(
            available_resources=resources,
            learner_state=state,
            cached_explanations={"RES_CURR": "cached"},
        )
        self.assertTrue(manifest["offline_mode"])
        self.assertEqual(manifest["total_prioritized"], 2)  # Duplicate prevented
        self.assertEqual(manifest["manifest"][0]["resource_id"], "RES_CURR")
        self.assertIn("Voltage", manifest["missing_resources"])


if __name__ == "__main__":
    unittest.main()
