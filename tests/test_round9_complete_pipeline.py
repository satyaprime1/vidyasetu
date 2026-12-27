"""End-to-end tests for Competency Roadmap, Unified Rounds 5–9 Pipeline & System Benchmark."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from ai import (
    VidyaSetuAIPipeline,
    generate_competency_roadmap,
    run_complete_system_benchmark,
    run_guided_experiment,
    verify_milestone_completion,
)


class TestRound9CompletePipeline(unittest.TestCase):
    def test_competency_roadmap_respects_weekly_minutes_budget(self) -> None:
        passport = {
            "student_id": "s1",
            "development_recommendations": [
                {"competency_id": "scientific_inquiry", "competency_name": "Scientific Inquiry", "priority": "high", "reason": "Gap", "recommended_action": "Lab"},
                {"competency_id": "practical_application", "competency_name": "Practical Application", "priority": "high", "reason": "Gap", "recommended_action": "Project"},
                {"competency_id": "communication_and_teach_back", "competency_name": "Teach-Back", "priority": "medium", "reason": "Insufficient", "recommended_action": "Viva"},
            ],
        }
        capped = generate_competency_roadmap(passport, weekly_minutes=45)
        self.assertLessEqual(capped["total_allocated_minutes"], 45)
        self.assertEqual(len(capped["steps"]), 2)

        unbounded = generate_competency_roadmap(passport, weekly_minutes=None)
        self.assertIsNone(unbounded["total_allocated_minutes"])
        self.assertEqual(len(unbounded["steps"]), 3)

    def test_unified_round9_pipeline_runs_offline_end_to_end(self) -> None:
        ref = datetime(2026, 12, 27, 9, 0, tzinfo=timezone.utc)
        lab = run_guided_experiment(
            "ohms_law",
            student_conclusion="As resistance increases, electric current decreases.",
        )
        m1 = verify_milestone_completion("understand_problem", "This circuit demonstrates electric current.")

        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            pipe = VidyaSetuAIPipeline()
            out = pipe.run_complete_learning_cycle(
                student_id="class8_demo",
                quiz_attempts=[
                    {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (ref - timedelta(days=5)).isoformat()},
                    {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (ref - timedelta(days=2)).isoformat()},
                    {"topic": "Electric Current", "score": 7, "total": 10, "timestamp": (ref - timedelta(days=4)).isoformat()},
                    {"topic": "Electric Current", "score": 8, "total": 10, "timestamp": (ref - timedelta(days=1)).isoformat()},
                ],
                lab_results=[lab],
                project_milestones=[m1],
                preferred_language="bilingual",
                weekly_minutes=60,
                reference_time=ref,
                offline_mode=True,
            )

        self.assertFalse(out["gemini_called"])
        self.assertEqual(out["exam_readiness"]["readiness_status"], "evaluated")
        self.assertTrue(out["multimodal_package"]["package_validated"])
        self.assertTrue(out["multimodal_package"]["consistency_audit"]["consistent"])
        self.assertGreater(len(out["project_recommendations"]), 0)
        self.assertGreaterEqual(out["skill_passport"]["evidence_summary"]["total_validated_records"], 6)
        self.assertGreater(len(out["competency_roadmap"]["steps"]), 0)

    def test_complete_system_benchmark_passes_all_checks(self) -> None:
        bench = run_complete_system_benchmark()
        self.assertTrue(bench["all_benchmarks_passed"])
        self.assertTrue(all(bench["checks"].values()))


if __name__ == "__main__":
    unittest.main()
