"""Integration tests for Round 9 Skill Passport comparison, Socratic sessions, collaboration, and cohort trends."""

from __future__ import annotations

import unittest

from ai import (
    CollaborativeSessionManager,
    CompetencyPassportEngine,
    SocraticDebateSession,
    compare_cohort_trends,
    compare_skill_passports,
    discover_cohort_learning_patterns,
    format_passport_summary,
)


class TestRound9IntegrationAndTrends(unittest.TestCase):
    def test_skill_passport_comparison_and_bilingual_summary(self) -> None:
        eng = CompetencyPassportEngine()
        prev = eng.generate_passport(
            student_id="s1",
            quiz_attempts=[{"topic": "Electric Charge", "score": 5, "total": 10}],
        )
        curr = eng.generate_passport(
            student_id="s1",
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 9, "total": 10},
                {"topic": "Electric Current", "score": 9, "total": 10},
            ],
            teach_back_results=[
                {"status": "evaluated", "topic": "Electric Current", "concept_coverage": 0.90}
            ],
        )
        diff = compare_skill_passports(prev, curr)
        self.assertEqual(diff["evidence_delta"], 2)
        self.assertGreaterEqual(diff["proficient_delta"], 2)
        self.assertGreaterEqual(len(diff["improved_competencies"]), 2)

        te_summary = format_passport_summary(curr, language="te")
        self.assertIn("విద్యార్థి నైపుణ్య పాస్‌పోర్ట్", te_summary)
        en_summary = format_passport_summary(curr, language="en")
        self.assertIn("Student Skill Passport", en_summary)

    def test_socratic_debate_session_tracks_reasoning_growth(self) -> None:
        session = SocraticDebateSession(
            topic="Electric Current",
            reference_evidence=["Parallel circuits give each branch full voltage and use more wire."],
        )
        t1 = session.submit_argument("Parallel circuits are better for home lights.")
        self.assertIsNotNone(t1["counterexample_prompt"])
        t2 = session.submit_argument(
            "Parallel circuits are better because each bulb gets full voltage. "
            "However, parallel wiring uses more wire."
        )
        self.assertIsNone(t2["counterexample_prompt"])
        summary = session.build_summary()
        self.assertEqual(summary["turn_count"], 2)
        self.assertTrue(summary["reasoning_improved"])
        self.assertTrue(summary["opinion_neutral_scoring"])

    def test_collaborative_session_manager_and_cohort_trends(self) -> None:
        mgr = CollaborativeSessionManager()
        started = mgr.start_sessions(
            [
                {
                    "student_id": "s1",
                    "competency_profiles": [{"competency_id": "conceptual_understanding", "proficiency": "proficient"}],
                },
                {
                    "student_id": "s2",
                    "competency_profiles": [{"competency_id": "practical_application", "proficiency": "proficient"}],
                },
            ],
            target_topic="Electric Current",
            language="en",
        )
        self.assertTrue(started["ok"])
        self.assertEqual(started["session_count"], 1)

        done = mgr.complete_session(
            topic="Electric Current",
            expected_concepts=["flow of electric charge", "closed circuit"],
            contributions=[
                {"student_id": "s1", "response": "Electric current is the flow of electric charge."},
                {"student_id": "s2", "response": "A closed circuit lets current light the LED."},
            ],
        )
        self.assertEqual(done["group_understanding_percent"], 100.0)
        self.assertEqual(len(done["passport_evidence_updates"]), 2)

        baseline = discover_cohort_learning_patterns(
            [{"anon_id": f"a{i}", "topic": "Voltage", "score": 4, "total": 10} for i in range(6)],
            min_cohort_size=5,
        )
        current = discover_cohort_learning_patterns(
            [{"anon_id": f"b{i}", "topic": "Voltage", "score": 7, "total": 10} for i in range(6)],
            min_cohort_size=5,
        )
        trends = compare_cohort_trends(baseline, current)
        self.assertTrue(trends["ok"])
        self.assertEqual(trends["improved_topics"][0]["topic"], "Voltage")
        self.assertEqual(trends["improved_topics"][0]["error_reduction_percent"], 30.0)
        self.assertTrue(trends["observational_correlation_only"])


if __name__ == "__main__":
    unittest.main()
