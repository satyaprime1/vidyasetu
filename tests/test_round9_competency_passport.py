"""Comprehensive tests for Round 9 AI Competency Intelligence & Student Skill Passport Engine."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from ai import (
    CompetencyPassportEngine,
    aggregate_validated_evidence,
    evaluate_teach_back,
    evaluate_what_if_prediction,
    generate_what_if_challenge,
    run_guided_experiment,
    verify_milestone_completion,
)


class TestRound9CompetencyPassport(unittest.TestCase):
    def test_evidence_aggregator_rejects_unverified_records(self) -> None:
        agg = aggregate_validated_evidence(
            quiz_attempts=[{"topic": "Electricity", "score": None, "total": 10}],
            project_milestones=[verify_milestone_completion("understand_problem", "")],
            teach_back_results=[evaluate_teach_back(topic="Electricity", expected_concepts=["current"], student_explanation="")],
        )
        self.assertEqual(agg["total_validated_records"], 0)
        self.assertEqual(agg["rejected_unverified_records"], 3)

    def test_full_multimodal_skill_passport_offline(self) -> None:
        lab = run_guided_experiment(
            "ohms_law",
            student_conclusion="As resistance increases, electric current decreases.",
        )
        wif = evaluate_what_if_prediction(
            generate_what_if_challenge(experiment_id="ohms_law", difficulty="easy"),
            "Current decreases by half.",
        )
        m1 = verify_milestone_completion("understand_problem", "This circuit demonstrates electric current.")
        m2 = verify_milestone_completion("study_concept", "Charge flows in a closed loop.")
        tb = evaluate_teach_back(
            topic="Electric Current",
            expected_concepts=["flow of electric charge", "closed circuit", "voltage"],
            student_explanation="Electric current is the flow of electric charge in a closed circuit.",
        )

        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            eng = CompetencyPassportEngine()
            passport = eng.generate_passport(
                student_id="class8_student_1",
                quiz_attempts=[
                    {"topic": "Electric Charge", "score": 9, "total": 10},
                    {"topic": "Electric Current", "score": 8, "total": 10},
                ],
                lab_results=[lab],
                what_if_results=[wif],
                project_milestones=[m1, m2],
                teach_back_results=[tb],
                mock_exam_results=[{"subject": "Science", "percentage": 85.0}],
                offline_mode=True,
            )

        self.assertFalse(passport["gemini_called"])
        self.assertEqual(passport["evidence_summary"]["total_validated_records"], 8)
        self.assertIn("Conceptual Understanding", passport["demonstrated_strengths"])
        self.assertIn("Scientific Inquiry & Prediction", passport["demonstrated_strengths"])
        self.assertIn("Practical & Project Application", passport["demonstrated_strengths"])
        self.assertIn("Analytical & Numerical Problem Solving", passport["demonstrated_strengths"])
        self.assertGreaterEqual(passport["verified_proficient_competencies"], 4)

    def test_insufficient_evidence_never_claims_proficiency(self) -> None:
        eng = CompetencyPassportEngine()
        passport = eng.generate_passport(
            student_id="new_student",
            quiz_attempts=[{"topic": "Electric Charge", "score": 10, "total": 10}],
        )
        self.assertEqual(passport["verified_proficient_competencies"], 0)
        self.assertEqual(len(passport["insufficient_evidence_areas"]), 5)


if __name__ == "__main__":
    unittest.main()
