"""Comprehensive tests for VidyaSetu Round 7 AI Project-Based Learning Mentor Engine."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from ai import (
    ProjectMentorEngine,
    ProjectSessionContext,
    evaluate_project_learning_system,
    evaluate_project_reasoning,
    find_cross_subject_projects,
    generate_project_plan,
    guide_project_stage,
    map_concepts_to_projects,
    recommend_projects,
    suggest_project_improvements,
    troubleshoot_project_issue,
    validate_project_safety,
    verify_milestone_completion,
)


class TestRound7ProjectLearning(unittest.TestCase):
    def test_concept_to_project_mapping_and_safety(self) -> None:
        projects = map_concepts_to_projects(concepts=["Electric Current"], lesson_id="PHY_ELEC")
        self.assertGreaterEqual(len(projects), 2)
        for p in projects:
            joined_safety = " ".join(p["safety_precautions"]).lower()
            self.assertIn("never", joined_safety)

    def test_recommender_respects_level_and_unavailable_resources(self) -> None:
        recs = recommend_projects(
            student_level="Beginner",
            studied_concepts=["Electric Current", "Voltage"],
            unavailable_resources=["LDR sensor", "breadboard"],
        )
        rec_ids = [r["project_id"] for r in recs["recommendations"]]
        self.assertIn("proj_elec_led_circuit", rec_ids)
        self.assertNotIn("proj_elec_night_light", rec_ids)
        self.assertGreater(len(recs["excluded_due_to_unavailable_resources"]), 0)

    def test_project_plan_completeness_and_no_fabricated_costs(self) -> None:
        plan = generate_project_plan("proj_elec_led_circuit")
        self.assertTrue(plan["found"])
        self.assertEqual(plan["estimated_budget"]["status"], "not_estimated")
        self.assertIsNone(plan["estimated_budget"]["estimated_total"])
        self.assertGreaterEqual(len(plan["implementation_steps"]), 5)

        bad_plan = generate_project_plan("nonexistent_id")
        self.assertFalse(bad_plan["found"])

    def test_milestone_verification_rejects_empty_click_and_accepts_understanding(self) -> None:
        empty_res = verify_milestone_completion("understand_problem", "")
        self.assertFalse(empty_res["completed"])

        good_res = verify_milestone_completion(
            "study_concept",
            "Electric charge flows through a closed circuit to light the LED.",
        )
        self.assertTrue(good_res["completed"])

    def test_practical_evaluator_handles_insufficient_and_valid_evidence(self) -> None:
        insuff = evaluate_project_reasoning(
            project_title="Simple Low-Voltage LED Circuit",
            expected_concepts=["Electric Current", "Voltage"],
            student_reasoning="It worked.",
        )
        self.assertEqual(insuff["status"], "insufficient_evidence")
        self.assertFalse(insuff["approved"])

        valid = evaluate_project_reasoning(
            project_title="Simple Low-Voltage LED Circuit",
            expected_concepts=["Electric Current", "Voltage"],
            student_reasoning="Battery voltage pushed electric current through the closed circuit.",
            observed_result="The LED glowed brightly when the paperclip switch closed.",
            troubleshooting_notes="Initially LED polarity was reversed so I flipped the LED legs.",
        )
        self.assertEqual(valid["status"], "evaluated")
        self.assertTrue(valid["approved"])
        self.assertGreaterEqual(valid["score"], 3.0)

    def test_cross_subject_telugu_offline_and_end_to_end_electricity_demo(self) -> None:
        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            eng = ProjectMentorEngine()
            disc = eng.discover_and_recommend(
                student_level="Beginner",
                studied_concepts=["Electric Current", "Voltage"],
                lesson_id="PHY_ELEC",
            )
            self.assertFalse(disc["gemini_called"])
            self.assertGreater(len(disc["cross_subject_projects"]), 0)

            started = eng.start_project("proj_elec_led_circuit", language="te")
            self.assertTrue(started["plan"]["found"])
            self.assertEqual(started["initial_guidance"]["language"], "te")
            self.assertFalse(started["initial_guidance"]["gemini_called"])

            trouble = troubleshoot_project_issue("My LED is not glowing", language="te", offline_mode=True)
            self.assertTrue(trouble["matched"])
            self.assertFalse(trouble["gemini_called"])

            m1 = verify_milestone_completion("understand_problem", "This circuit demonstrates electric current.")
            m2 = verify_milestone_completion("study_concept", "Charge flows in a closed loop.")
            completed = eng.complete_and_evaluate(
                project_title="Simple Low-Voltage LED Circuit",
                expected_concepts=["Electric Current", "Voltage"],
                verified_milestones=[m1, m2],
                student_reasoning="The 3V battery voltage drives electric current when the switch closes.",
                observed_result="LED lit up cleanly.",
                challenges_encountered=["LED did not glow at first"],
                solutions_attempted=["Reversed LED polarity"],
                final_reflection="I learned that LEDs only allow current in one direction in a closed circuit.",
            )
            self.assertEqual(completed["portfolio_entry"]["portfolio_status"], "verified_project_completion")
            self.assertEqual(len(completed["portfolio_entry"]["completed_milestones"]), 2)

    def test_safety_rejection_context_continuity_improvements_and_eval(self) -> None:
        unsafe = validate_project_safety({"title": "AC Lamp", "required_components": ["230V wall socket"]})
        self.assertFalse(unsafe["safe"])

        ctx = ProjectSessionContext(project_id="proj_elec_led_circuit")
        ctx.record_turn(stage_id="understand_problem", student_response="Builds a safe 3V LED circuit.")
        ctx.mark_milestone_verified("understand_problem")
        self.assertEqual(ctx.to_summary()["turn_count"], 1)

        imp = suggest_project_improvements(
            project_id="proj_elec_led_circuit",
            observed_results="LED glowed brightly on 3V cell.",
        )
        self.assertEqual(imp["status"], "evaluated")
        self.assertGreater(len(imp["suggested_improvements"]), 0)

        ev = evaluate_project_learning_system()
        self.assertTrue(ev["safety_compliance_passed"])
        self.assertEqual(ev["false_completion_rate"], 0.0)
        self.assertTrue(ev["portfolio_truthfulness_passed"])


if __name__ == "__main__":
    unittest.main()
