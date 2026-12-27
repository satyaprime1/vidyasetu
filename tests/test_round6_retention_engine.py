"""Comprehensive tests for VidyaSetu Round 6 Longitudinal Retention Intelligence Engine."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from ai import (
    LONGITUDINAL_STATES,
    REVISION_STRATEGIES,
    RetentionIntelligenceEngine,
    adjusted_retention_probability,
    analyze_longitudinal_history,
    baseline_exponential_decay,
    evaluate_active_recall,
    evaluate_long_term_retention,
    evaluate_retention_models,
    generate_active_recall_set,
    generate_revision_schedule,
    plan_prerequisite_aware_revision,
    predict_concept_retention,
    predict_retention_for_profile,
    rank_learning_priorities,
    select_revision_strategy,
)
from ai.cognitive_engine.concept_graph import ConceptGraph, ConceptNode


class TestRound6RetentionEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.ref_time = datetime(2026, 12, 27, 9, 0, tzinfo=timezone.utc)

    def test_longitudinal_states_classified_accurately(self) -> None:
        attempts = [
            # Electric Charge: 3 attempts + 1 revision, recent 90% -> currently_understood
            {"topic": "Electric Charge", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=8)).isoformat()},
            {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=5)).isoformat()},
            {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
            # Electric Current: earlier 85%, recent 50% -> retention_decline
            {"topic": "Electric Current", "score": 85, "total": 100, "timestamp": (self.ref_time - timedelta(days=12)).isoformat()},
            {"topic": "Electric Current", "score": 50, "total": 100, "timestamp": (self.ref_time - timedelta(days=1)).isoformat(), "is_correct": False},
            # Voltage: 2 attempts, recent 80%, no revision -> newly_learned
            {"topic": "Voltage", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=3)).isoformat()},
            {"topic": "Voltage", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
            # Resistance: 1 attempt -> insufficient_evidence
            {"topic": "Resistance", "score": 6, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
            # Magnetism: 18 days ago with 80% -> requires_reassessment
            {"topic": "Magnetism", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=20)).isoformat()},
            {"topic": "Magnetism", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=18)).isoformat()},
        ]
        revisions = [
            {"topic": "Electric Charge", "outcome": "passed", "timestamp": (self.ref_time - timedelta(days=3)).isoformat()}
        ]
        profile = analyze_longitudinal_history(
            quiz_attempts=attempts,
            revision_history=revisions,
            reference_time=self.ref_time,
        )
        by_topic = {c["topic"]: c for c in profile["concept_profiles"]}
        self.assertEqual(by_topic["Electric Charge"]["state"], "currently_understood")
        self.assertEqual(by_topic["Electric Current"]["state"], "retention_decline")
        self.assertEqual(by_topic["Voltage"]["state"], "newly_learned")
        self.assertEqual(by_topic["Resistance"]["state"], "insufficient_evidence")
        self.assertEqual(by_topic["Magnetism"]["state"], "requires_reassessment")
        self.assertEqual(set(LONGITUDINAL_STATES), set(profile["state_summary"].keys()))

    def test_forgetting_model_and_cold_start_guard(self) -> None:
        base_7 = baseline_exponential_decay(7.0, half_life_days=7.0)
        self.assertAlmostEqual(base_7, 0.5, places=2)

        high_rev = adjusted_retention_probability(
            days_elapsed=7.0, initial_accuracy=0.9, successful_revisions=2, repeated_mistakes=0
        )
        low_rev = adjusted_retention_probability(
            days_elapsed=7.0, initial_accuracy=0.5, successful_revisions=0, repeated_mistakes=3
        )
        self.assertGreater(high_rev["retention_probability"], low_rev["retention_probability"])

        cold = predict_concept_retention({"topic": "NewTopic", "attempt_count": 1})
        self.assertTrue(cold["cold_start"])
        self.assertEqual(cold["confidence"], "low")
        self.assertEqual(cold["risk_band"], "uncertain")
        self.assertIsNone(cold["forgetting_risk"])

    def test_spaced_revision_scheduler_deduplicates_and_respects_pending(self) -> None:
        profile = analyze_longitudinal_history(
            quiz_attempts=[
                {"topic": "Electric Current", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=15)).isoformat()},
                {"topic": "Electric Current", "score": 5, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
                {"topic": "Voltage", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=4)).isoformat()},
                {"topic": "Voltage", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
            ],
            reference_time=self.ref_time,
        )
        preds = predict_retention_for_profile(profile)
        sched = generate_revision_schedule(
            profile,
            preds,
            existing_pending_topics=["Voltage"],
            reference_time=self.ref_time,
        )
        topics = [item["topic"] for item in sched["schedule"]]
        self.assertIn("Electric Current", topics)
        self.assertNotIn("Voltage", topics)
        self.assertEqual(sched["schedule"][0]["priority"], "high")
        self.assertEqual(sched["source"], "local_scheduler")

    def test_prerequisite_aware_revision_ordering_and_cycle_safety(self) -> None:
        profile = analyze_longitudinal_history(
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 4, "total": 10, "timestamp": (self.ref_time - timedelta(days=10)).isoformat()},
                {"topic": "Electric Charge", "score": 4, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
                {"topic": "Electric Current", "score": 5, "total": 10, "timestamp": (self.ref_time - timedelta(days=5)).isoformat()},
                {"topic": "Electric Current", "score": 5, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
            ],
            reference_time=self.ref_time,
        )
        plan = plan_prerequisite_aware_revision("Electric Current", profile)
        self.assertTrue(plan["prerequisite_review_needed"])
        self.assertEqual(plan["ordered_revision_sequence"][0], "Electric Charge")
        self.assertEqual(plan["ordered_revision_sequence"][-1], "Electric Current")

        # Cycle safety check on custom ConceptGraph
        g = ConceptGraph()
        g.add_concept(ConceptNode("A", "A", "Physics"))
        g.add_concept(ConceptNode("B", "B", "Physics"))
        g.add_relationship("A", "prerequisite_of", "B")
        with self.assertRaises(ValueError):
            g.add_relationship("B", "prerequisite_of", "A")

    def test_active_recall_prevents_pre_submission_leakage_and_grades(self) -> None:
        recall = generate_active_recall_set("Electric Current", difficulty="medium", limit=2, assessment_mode=True)
        self.assertGreater(recall["question_count"], 0)
        for q in recall["questions"]:
            self.assertNotIn("correct_answer", q)
            self.assertNotIn("explanation", q)

        pool_with_answers = generate_active_recall_set("Electric Current", difficulty="medium", limit=2, assessment_mode=False)["questions"]
        submissions = {}
        for idx, q in enumerate(pool_with_answers):
            qid = str(q.get("id") or q.get("question_id") or f"q_{idx + 1}")
            submissions[qid] = q["correct_answer"]
        graded = evaluate_active_recall(pool_with_answers, submissions)
        self.assertEqual(graded["accuracy_percent"], 100.0)

    def test_revision_strategy_selector_covers_modes(self) -> None:
        s1 = select_revision_strategy(
            {"topic": "Electric Current", "state": "retention_decline", "recent_accuracy_percent": 70.0, "repeated_mistakes": 0},
        )
        self.assertEqual(s1["strategy"], "ACTIVE_RECALL")

        s2 = select_revision_strategy(
            {"topic": "Voltage", "state": "retention_decline", "recent_accuracy_percent": 45.0, "repeated_mistakes": 2, "misconception_tags": ["unit_confusion"]},
        )
        self.assertEqual(s2["strategy"], "MISCONCEPTION_CORRECTION")
        self.assertIn(s1["strategy"], REVISION_STRATEGIES)

    def test_long_term_retention_evaluator_stages(self) -> None:
        res = evaluate_long_term_retention(
            topic="Electric Current",
            initial_score=4,
            initial_total=10,
            immediate_score=9,
            immediate_total=10,
            delayed_score=8,
            delayed_total=10,
            days_between_immediate_and_delayed=14,
            corrected_misconceptions=["current_vs_voltage"],
        )
        self.assertEqual(res["retention_outcome"], "sustained_mastery")
        self.assertEqual(res["retention_gain_percent"], 40.0)
        self.assertEqual(res["post_revision_decay_percent"], 10.0)

    def test_bounded_learning_priority_engine(self) -> None:
        priorities = rank_learning_priorities(
            revision_schedule={
                "schedule": [
                    {"topic": "Electric Current", "priority": "high", "is_due_now": True, "forgetting_risk": 0.72, "due_date": "2026-12-27", "reason": "Declining"},
                    {"topic": "Voltage", "priority": "medium", "is_due_now": False, "forgetting_risk": 0.35, "due_date": "2026-12-30", "reason": "Newly learned"},
                ]
            },
            incomplete_lessons=["Lesson 4: Magnetism", "Lesson 5: Light"],
            max_actions=3,
        )
        self.assertEqual(len(priorities["recommended_actions"]), 3)
        self.assertEqual(priorities["recommended_actions"][0]["target"], "Electric Current")

    def test_offline_mode_never_calls_gemini_and_electricity_demo(self) -> None:
        # Realistic 13-step Electricity student longitudinal scenario
        attempts = [
            {"topic": "Electric Charge", "lesson_id": "PHY_ELEC", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=14)).isoformat()},
            {"topic": "Electric Charge", "lesson_id": "PHY_ELEC", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=4)).isoformat()},
            {"topic": "Electric Current", "lesson_id": "PHY_ELEC", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=12)).isoformat()},
            {"topic": "Electric Current", "lesson_id": "PHY_ELEC", "score": 5, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat(), "is_correct": False, "misconception": "current_vs_voltage"},
            {"topic": "Voltage", "lesson_id": "PHY_ELEC", "score": 7, "total": 10, "timestamp": (self.ref_time - timedelta(days=3)).isoformat()},
            {"topic": "Voltage", "lesson_id": "PHY_ELEC", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
        ]
        revisions = [
            {"topic": "Electric Charge", "outcome": "passed", "timestamp": (self.ref_time - timedelta(days=6)).isoformat()},
        ]
        progress = [
            {"lesson_id": "PHY_ELEC", "lesson_title": "Electricity", "completed": True},
            {"lesson_id": "PHY_MAG", "lesson_title": "Magnetism", "completed": False},
        ]

        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            engine = RetentionIntelligenceEngine()
            result = engine.run(
                quiz_attempts=attempts,
                revision_history=revisions,
                progress_records=progress,
                preferred_language="te",
                reference_time=self.ref_time,
                offline_mode=True,
            )

        self.assertFalse(result["gemini_called"])
        self.assertEqual(result["source"], "local_retention_engine")
        self.assertGreaterEqual(result["longitudinal_profile"]["total_concepts_tracked"], 3)
        self.assertEqual(result["revision_strategies"]["Electric Current"]["preferred_language"], "te")
        self.assertGreater(len(result["learning_priorities"]["recommended_actions"]), 0)

    def test_chronological_evaluation_compares_baseline_and_adjusted(self) -> None:
        report = evaluate_retention_models()
        self.assertEqual(report["sample_count"], 10)
        self.assertGreaterEqual(
            report["adjusted_model"]["accuracy"],
            report["baseline"]["accuracy"],
        )
        self.assertLessEqual(
            report["adjusted_model"]["brier_score"],
            report["baseline"]["brier_score"],
        )


if __name__ == "__main__":
    unittest.main()
