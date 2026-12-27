"""Tests for VidyaSetu Round 6 Assessment Intelligence Expansion."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from ai import (
    AssessmentIntelligenceEngine,
    ExamReadinessEngine,
    analyze_confidence_calibration,
    analyze_question_paper_coverage,
    build_combined_local_question_pool,
    evaluate_subjective_answer,
    parse_question_paper,
)


class TestRound6AssessmentIntelligence(unittest.TestCase):
    def test_parse_question_paper_extracts_sections_marks_options_and_topics(self) -> None:
        paper = """
        Section A - Objective
        1. Which gas is released during photosynthesis? (1 mark)
        (a) Nitrogen
        (b) Oxygen
        (c) Carbon dioxide
        (d) Hydrogen

        Section B - Short & Numerical
        2. Explain why grooves are made on shoe soles to increase friction. [2M]
        3. Calculate the pressure if a force of 20 N acts on an area of 4 m^2. (4 marks)
        """
        parsed = parse_question_paper(paper)
        self.assertEqual(parsed["question_count"], 3)
        self.assertEqual(parsed["total_marks"], 7)

        q1, q2, q3 = parsed["questions"]
        self.assertEqual(q1["topic"], "Photosynthesis")
        self.assertEqual(q1["question_type"], "mcq")
        self.assertEqual(len(q1["options"]), 4)
        self.assertEqual(q2["topic"], "Friction")
        self.assertEqual(q2["difficulty"], "medium")
        self.assertEqual(q3["topic"], "Force and Pressure")
        self.assertEqual(q3["difficulty"], "hard")

    def test_subjective_answer_evaluator_text_ocr_and_image_boundary(self) -> None:
        res = evaluate_subjective_answer(
            question="What is electric current?",
            student_answer="Electric current is the f|ow of electric-\n charge through a closed circuit.",
            key_concepts=["flow of electric charge", "closed circuit", "ammeter"],
            max_marks=3.0,
            input_mode="ocr_text",
        )
        self.assertEqual(res["status"], "evaluated")
        self.assertEqual(res["marks_awarded"], 2.0)
        self.assertIn("ammeter", res["missing_concepts"])

        img_res = evaluate_subjective_answer(
            question="What is electric current?",
            student_answer=None,
            input_mode="image",
        )
        self.assertEqual(img_res["status"], "ocr_required")

    def test_confidence_calibration_detects_overconfidence_and_underconfidence(self) -> None:
        records = [
            {"topic": "Electric Current", "confidence": "high", "accuracy": 0.40},
            {"topic": "Electric Current", "confidence": 5, "accuracy": 0.30},
            {"topic": "Photosynthesis", "confidence": "low", "accuracy": 0.90},
            {"topic": "Photosynthesis", "confidence": 2, "accuracy": 0.95},
            {"topic": "Friction", "confidence": 0.60, "accuracy": 0.65},
        ]
        cal = analyze_confidence_calibration(records)
        self.assertIn("Electric Current", cal["overconfident_blind_spots"])
        self.assertIn("Photosynthesis", cal["underconfident_topics"])
        by_topic = {t["topic"]: t for t in cal["topic_calibrations"]}
        self.assertEqual(by_topic["Friction"]["calibration_status"], "insufficient_evidence")

    def test_engine_runs_offline_without_gemini(self) -> None:
        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            eng = AssessmentIntelligenceEngine()
            out = eng.analyze_paper_and_responses(
                question_paper_text="1. Define electric current. (1 mark)",
                subjective_submissions=[
                    {
                        "question": "Define electric current.",
                        "student_answer": "Flow of electric charge in a circuit.",
                        "key_concepts": ["flow of electric charge", "circuit"],
                        "max_marks": 2.0,
                    }
                ],
                confidence_records=[
                    {"topic": "Electric Current", "confidence": "high", "accuracy": 0.40},
                    {"topic": "Electric Current", "confidence": "high", "accuracy": 0.50},
                ],
                offline_mode=True,
            )
        self.assertFalse(out["gemini_called"])
        self.assertEqual(out["parsed_paper"]["question_count"], 1)
        self.assertEqual(out["subjective_evaluation"]["total_marks_awarded"], 2.0)
        self.assertIn("Electric Current", out["confidence_calibration"]["overconfident_blind_spots"])

    def test_paper_coverage_cache_immutability_and_readiness_confidence_integration(self) -> None:
        parsed = parse_question_paper("1. Define electric current. (1 mark)\n2. What is photosynthesis? (1 mark)")
        cov = analyze_question_paper_coverage(parsed)
        self.assertEqual(cov["covered_count"], 2)
        self.assertIn("Voltage", cov["missing_syllabus_topics"])

        pool1 = build_combined_local_question_pool()
        first_q = pool1[0]["question"]
        pool1[0]["question"] = "MUTATED"
        pool1[0]["options"].append("EXTRA")
        pool2 = build_combined_local_question_pool()
        self.assertEqual(pool2[0]["question"], first_q)
        self.assertEqual(len(pool2[0]["options"]), 4)

        eng = ExamReadinessEngine()
        res = eng.evaluate(
            quiz_attempts=[
                {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": "2026-12-20T09:00:00+00:00"},
                {"topic": "Electric Charge", "score": 9, "total": 10, "timestamp": "2026-12-25T09:00:00+00:00"},
                {"topic": "Electric Current", "score": 5, "total": 10, "timestamp": "2026-12-21T09:00:00+00:00"},
                {"topic": "Electric Current", "score": 4, "total": 10, "timestamp": "2026-12-26T09:00:00+00:00"},
            ],
            confidence_records=[
                {"topic": "Voltage", "confidence": "high", "accuracy": 0.35},
                {"topic": "Voltage", "confidence": "high", "accuracy": 0.40},
            ],
            offline_mode=True,
        )
        phases = {s["topic"]: s["phase"] for s in res["preparation_plan"]["study_sequence"]}
        self.assertEqual(phases.get("Voltage"), "confidence_recalibration")

        sub_attempts = AssessmentIntelligenceEngine.subjective_evaluations_to_attempts(
            [{"status": "evaluated", "question": "Define voltage.", "marks_awarded": 1.5, "max_marks": 2.0}],
            topic_by_question={"Define voltage.": "Voltage"},
            timestamp="2026-12-27T09:00:00+00:00",
        )
        self.assertEqual(len(sub_attempts), 1)
        self.assertEqual(sub_attempts[0]["topic"], "Voltage")
        self.assertEqual(sub_attempts[0]["score"], 1.5)


if __name__ == "__main__":
    unittest.main()
