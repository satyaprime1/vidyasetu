"""Tests for VidyaSetu Round 6 Assessment Intelligence Expansion."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from ai import (
    AssessmentIntelligenceEngine,
    analyze_confidence_calibration,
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


if __name__ == "__main__":
    unittest.main()
