"""Comprehensive tests for Round 7 AI Project Feasibility, Resource & Safety Auditor."""

from __future__ import annotations

import unittest

from ai import (
    ProjectMentorEngine,
    audit_project_feasibility,
    audit_project_safety,
    evaluate_project_difficulty,
    validate_project_budget,
    validate_project_resources,
)


class TestRound7FeasibilityAuditor(unittest.TestCase):
    def test_feasible_project_with_all_resources_and_within_budget(self) -> None:
        pricing = {
            "3V coin cell or 2x AA battery": 20.0,
            "LED": 5.0,
            "220-ohm resistor": 2.0,
            "copper wire": 10.0,
            "paperclip switch": 3.0,
        }
        audit = audit_project_feasibility(
            project_id="proj_elec_led_circuit",
            student_level="Beginner",
            mastered_concepts=["Electric Charge", "Electric Current", "Voltage"],
            available_resources=list(pricing.keys()),
            student_budget=50.0,
            verified_pricing=pricing,
        )
        self.assertEqual(audit["feasibility_status"], "feasible")
        self.assertEqual(audit["safety_status"], "safe")
        self.assertEqual(audit["estimated_budget"]["budget_status"], "within_budget")
        self.assertFalse(audit["review_required"])
        self.assertFalse(audit["gemini_called"])

    def test_missing_components_and_justified_alternatives(self) -> None:
        res = validate_project_resources(
            ["LDR sensor", "LED", "breadboard"],
            available_resources=["LED"],
            unavailable_resources=["breadboard"],
        )
        self.assertEqual(res["resource_status"], "missing_resources")
        self.assertIn("breadboard", res["alternative_components"])
        self.assertIn("LDR sensor", res["missing_components"])

    def test_budget_overrun_and_unverified_pricing(self) -> None:
        unverified = validate_project_budget(["LED", "battery"], student_budget=30.0)
        self.assertEqual(unverified["budget_status"], "unverified_pricing")
        self.assertIsNone(unverified["estimated_cost"])

        over = validate_project_budget(
            ["LED", "battery"],
            student_budget=15.0,
            verified_pricing={"LED": 5.0, "battery": 20.0},
        )
        self.assertEqual(over["budget_status"], "over_budget")
        self.assertEqual(over["overrun_amount"], 10.0)

    def test_difficulty_and_missing_prerequisites(self) -> None:
        diff = evaluate_project_difficulty(
            {"difficulty": "Intermediate", "concepts": ["Voltage", "Resistance"]},
            student_level="Beginner",
            mastered_concepts=[],
        )
        self.assertIn(diff["difficulty_status"], ("Requires simplification", "Not suitable"))
        self.assertGreater(len(diff["missing_prerequisites"]), 0)

    def test_unsafe_and_uncertain_safety_never_approved(self) -> None:
        unsafe = audit_project_feasibility(
            project_spec={
                "project_id": "custom_mains",
                "title": "AC Bulb Test",
                "required_components": ["230V wall socket", "bulb"],
                "difficulty": "Beginner",
            }
        )
        self.assertEqual(unsafe["feasibility_status"], "rejected_unsafe")
        self.assertEqual(unsafe["safety_status"], "unsafe_rejected")
        self.assertTrue(unsafe["review_required"])

        uncertain = audit_project_safety(
            {"title": "Liquid Test", "required_components": ["unknown chemical", "beaker"]}
        )
        self.assertEqual(uncertain["safety_status"], "uncertain_review_required")

    def test_engine_start_project_includes_feasibility_audit(self) -> None:
        eng = ProjectMentorEngine()
        started = eng.start_project(
            "proj_elec_led_circuit",
            student_level="Beginner",
            unavailable_resources=["paperclip switch"],
        )
        self.assertIn("feasibility_audit", started)
        self.assertEqual(started["feasibility_audit"]["resource_status"], "alternatives_available")


if __name__ == "__main__":
    unittest.main()
