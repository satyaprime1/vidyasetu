"""Comprehensive tests for Round 9 Collaborative, Critical Thinking & Learning Pattern Engines."""

from __future__ import annotations

import unittest

from ai import (
    discover_cohort_learning_patterns,
    evaluate_group_contributions,
    evaluate_student_argument,
    form_balanced_learning_groups,
    generate_collaborative_task,
    generate_discussion_prompt,
    validate_cohort_privacy,
)


class TestRound9CollaborativeAndCritical(unittest.TestCase):
    def test_collaborative_group_matching_privacy_and_insufficient_participants(self) -> None:
        insuff = form_balanced_learning_groups([{"student_id": "s1"}], target_topic="Electric Current")
        self.assertEqual(insuff["status"], "insufficient_participants")

        students = [
            {
                "student_id": "s1",
                "competency_profiles": [
                    {"competency_id": "conceptual_understanding", "proficiency": "proficient"},
                    {"competency_id": "practical_application", "proficiency": "emerging"},
                ],
            },
            {
                "student_id": "s2",
                "competency_profiles": [
                    {"competency_id": "conceptual_understanding", "proficiency": "developing"},
                    {"competency_id": "practical_application", "proficiency": "proficient"},
                ],
            },
        ]
        res = form_balanced_learning_groups(students, target_topic="Electric Current", group_size=2)
        self.assertEqual(res["status"], "groups_formed")
        grp = res["groups"][0]
        self.assertFalse(grp["private_profiles_exposed"])
        self.assertIn("conceptual_understanding", grp["complementary_competency_coverage"])
        self.assertIn("practical_application", grp["complementary_competency_coverage"])

        task = generate_collaborative_task(topic="Electric Current", members=grp["members"], language="en")
        self.assertEqual(len(task["member_subtasks"]), 2)

        eval_grp = evaluate_group_contributions(
            topic="Electric Current",
            expected_concepts=["flow of electric charge", "closed circuit", "battery"],
            contributions=[
                {"student_id": "s1", "response": "Electric current is the flow of electric charge in a closed circuit."},
                {"student_id": "s2", "response": "We use a 3V battery and switch safely."},
            ],
        )
        self.assertEqual(eval_grp["group_understanding_percent"], 100.0)
        self.assertFalse(eval_grp["gemini_called"])

    def test_socratic_debate_and_fair_bilingual_argument_analysis(self) -> None:
        te_prompt = generate_discussion_prompt("Electric Current", language="te")
        self.assertIn("సిరీస్", te_prompt["discussion_prompt"])

        strong_arg = evaluate_student_argument(
            topic="Electric Current",
            student_argument=(
                "Parallel circuits are better for homes because each bulb gets full voltage. "
                "However, parallel wiring uses more wire than series circuits."
            ),
            reference_evidence=["Parallel circuits give each branch full voltage and use more wire."],
        )
        self.assertEqual(strong_arg["status"], "evaluated")
        self.assertEqual(strong_arg["reasoning_score"], 5.0)
        self.assertTrue(strong_arg["opinion_neutral_scoring"])

        weak_arg = evaluate_student_argument(
            topic="Electric Current",
            student_argument="It is 999 volts always.",
            reference_evidence=["Household battery circuits use 3V to 9V safely."],
        )
        self.assertGreater(len(weak_arg["unsupported_claims"]), 0)

    def test_learning_pattern_discovery_privacy_threshold_and_correlation_guard(self) -> None:
        small_cohort = validate_cohort_privacy([{"student_id": "s1", "topic": "Voltage", "score": 2, "total": 10}], min_cohort_size=5)
        self.assertFalse(small_cohort["approved"])
        self.assertEqual(small_cohort["status"], "insufficient_cohort_size_privacy_guard")

        cohort_records = [
            {"anon_id": f"a{i}", "topic": "Voltage", "score": 4, "total": 10, "misconception": "current_vs_voltage", "revision_needed": True}
            for i in range(6)
        ]
        discovered = discover_cohort_learning_patterns(cohort_records, min_cohort_size=5)
        self.assertTrue(discovered["ok"])
        self.assertFalse(discovered["individual_records_exposed"])
        self.assertEqual(discovered["patterns"][0]["topic"], "Voltage")
        self.assertTrue(discovered["patterns"][0]["observational_correlation_only"])


if __name__ == "__main__":
    unittest.main()
