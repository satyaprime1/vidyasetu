"""Comprehensive tests for VidyaSetu Round 6 AI Exam Readiness & Smart Preparation Engine."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from ai import (
    COVERAGE_STATUSES,
    ExamReadinessEngine,
    analyze_mock_exam_performance,
    analyze_syllabus,
    analyze_syllabus_coverage,
    evaluate_exam_readiness,
    evaluate_readiness_calibration,
    explain_readiness_gaps,
    generate_exam_blueprint,
    generate_mock_exam,
    generate_preparation_plan,
)


class TestRound6ExamReadiness(unittest.TestCase):
    def setUp(self) -> None:
        self.ref_time = datetime(2026, 12, 27, 9, 0, tzinfo=timezone.utc)

    def test_syllabus_and_coverage_classification_does_not_equate_completion_with_mastery(self) -> None:
        syllabus = analyze_syllabus(subject="Science")
        self.assertGreaterEqual(syllabus["chapter_count"], 4)

        engine = ExamReadinessEngine()
        # Student completed PHY_ELEC lesson, but Electric Current accuracy dropped to 45%
        attempts = [
            {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=6)).isoformat()},
            {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
            {"topic": "Electric Current", "score": 8, "total": 10, "timestamp": (self.ref_time - timedelta(days=12)).isoformat()},
            {"topic": "Electric Current", "score": 4, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
            {"topic": "Photosynthesis", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=3)).isoformat()},
            {"topic": "Photosynthesis", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
        ]
        revisions = [
            {"topic": "Electric Charge", "outcome": "passed", "timestamp": (self.ref_time - timedelta(days=3)).isoformat()},
            {"topic": "Photosynthesis", "outcome": "passed", "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
        ]
        progress = [
            {"lesson_id": "PHY_ELEC", "lesson_title": "Electricity", "completed": True},
        ]

        res = engine.evaluate(
            quiz_attempts=attempts,
            revision_history=revisions,
            progress_records=progress,
            reference_time=self.ref_time,
            offline_mode=True,
        )
        by_topic = {t["topic"]: t for t in res["coverage_report"]["topic_reports"]}
        self.assertEqual(by_topic["Electric Charge"]["status"], "Strongly Understood")
        self.assertEqual(by_topic["Electric Current"]["status"], "Requires Revision")
        # Resistance has no quiz attempts even though PHY_ELEC lesson was marked completed -> Studied, NOT Strongly Understood
        self.assertEqual(by_topic["Resistance"]["status"], "Studied")
        self.assertEqual(by_topic["Friction"]["status"], "Not Started")
        self.assertEqual(set(COVERAGE_STATUSES), set(res["coverage_report"]["status_counts"].keys()))

    def test_insufficient_evidence_guard_on_readiness(self) -> None:
        engine = ExamReadinessEngine()
        res = engine.evaluate(
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 8, "total": 10, "timestamp": self.ref_time.isoformat()},
            ],
            reference_time=self.ref_time,
            offline_mode=True,
        )
        self.assertEqual(res["readiness_report"]["readiness_status"], "insufficient_evidence")
        self.assertIsNone(res["readiness_report"]["readiness_index"])
        self.assertEqual(res["readiness_report"]["confidence"], "low")

    def test_blueprint_and_mock_exam_prevent_duplicates_and_answer_leakage(self) -> None:
        syllabus = analyze_syllabus(subject="Science")
        bp = generate_exam_blueprint(syllabus, total_questions=6)
        self.assertEqual(bp["blueprint_type"], "suggested_practice_format")
        self.assertEqual(bp["total_questions"], 6)

        mock = generate_mock_exam(
            syllabus,
            mode="personalized",
            weak_topics=["Electric Current", "Voltage"],
            blueprint=bp,
            assessment_mode=True,
        )
        self.assertGreater(mock["question_count"], 0)
        texts = [q["question"].lower() for q in mock["questions"]]
        self.assertEqual(len(texts), len(set(texts)))
        for q in mock["questions"]:
            self.assertNotIn("correct_answer", q)
            self.assertNotIn("explanation", q)

    def test_mock_performance_analysis_and_readiness_update_offline(self) -> None:
        syllabus = analyze_syllabus(subject="Science")
        mock_with_ans = generate_mock_exam(
            syllabus,
            mode="general",
            total_questions=6,
            assessment_mode=False,
        )
        questions = mock_with_ans["questions"]
        # Answer first 4 correctly, last 2 incorrectly
        submitted = {}
        for idx, q in enumerate(questions):
            if idx < 4:
                submitted[q["question_id"]] = q["correct_answer"]
            else:
                wrong = [o for o in q["options"] if o != q["correct_answer"]][0]
                submitted[q["question_id"]] = wrong

        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            engine = ExamReadinessEngine()
            updated = engine.analyze_and_update_after_mock(
                questions_with_answers=questions,
                submitted_answers=submitted,
                prior_quiz_attempts=[
                    {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=5)).isoformat()},
                    {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
                    {"topic": "Electric Current", "score": 6, "total": 10, "timestamp": (self.ref_time - timedelta(days=4)).isoformat()},
                    {"topic": "Electric Current", "score": 7, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
                ],
                reference_time=self.ref_time,
                time_spent_minutes=14.5,
            )

        perf = updated["mock_performance"]
        self.assertEqual(perf["total_marks_obtained"], 4)
        self.assertEqual(perf["total_marks"], len(questions))
        self.assertEqual(len(perf["loss_explanations"]), len(questions) - 4)
        self.assertEqual(updated["updated_readiness"]["readiness_status"], "evaluated")
        self.assertIsNotNone(updated["updated_readiness"]["readiness_index"])

    def test_preparation_planner_does_not_invent_dates_or_study_time(self) -> None:
        engine = ExamReadinessEngine()
        res = engine.evaluate(
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=4)).isoformat()},
                {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": (self.ref_time - timedelta(days=2)).isoformat()},
                {"topic": "Electric Current", "score": 5, "total": 10, "timestamp": (self.ref_time - timedelta(days=5)).isoformat()},
                {"topic": "Electric Current", "score": 4, "total": 10, "timestamp": (self.ref_time - timedelta(days=1)).isoformat()},
            ],
            reference_time=self.ref_time,
            offline_mode=True,
        )
        plan = res["preparation_plan"]
        self.assertIsNone(plan["exam_date"])
        self.assertIsNone(plan["days_until_exam"])
        self.assertIsNone(plan["daily_study_minutes"])
        self.assertIn("Electric Current", plan["priority_topics"])
        self.assertGreater(len(res["readiness_explanations"]), 0)

    def test_readiness_calibration_beats_coverage_only_baseline(self) -> None:
        cal = evaluate_readiness_calibration()
        self.assertEqual(cal["sample_count"], 6)
        self.assertGreater(
            cal["evidence_readiness_accuracy"],
            cal["coverage_only_baseline_accuracy"],
        )


if __name__ == "__main__":
    unittest.main()
