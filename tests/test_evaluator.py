"""Unit tests for the AI response quality evaluation framework."""

from __future__ import annotations

import unittest

from ai.evaluator import REPRESENTATIVE_BENCHMARK_QUESTIONS, evaluate_ai_response


class TestEvaluator(unittest.TestCase):
    """Verify quality dimensions and honest human-review flags."""

    def test_valid_telugu_lesson_response_passes_evaluation(self) -> None:
        payload = {
            "success": True,
            "source": "gemini",
            "language": "te",
            "response_type": "explanation",
            "response": "కిరణజన్య సంయోగక్రియ ద్వారా ఆకుపచ్చ మొక్కలు సూర్యకాంతి సహాయంతో ఆహారాన్ని తయారు చేస్తాయి.",
            "error": None,
        }
        report = evaluate_ai_response(
            question="కిరణజన్య సంయోగక్రియ అంటే ఏమిటి?",
            response_payload=payload,
            lesson_content="మొక్కలు కిరణజన్య సంయోగక్రియ ద్వారా ఆహారాన్ని తయారు చేస్తాయి.",
            expected_keywords=["కిరణజన్య", "మొక్కలు"],
        )
        self.assertTrue(report["overall_pass"])
        self.assertTrue(report["language_consistent"])
        self.assertTrue(report["relevant_to_lesson"])
        self.assertTrue(report["needs_human_review"])
        self.assertFalse(report["factual_truth_guaranteed"])

    def test_english_text_when_telugu_requested_fails_language_consistency(self) -> None:
        payload = {
            "success": True,
            "source": "gemini",
            "language": "te",
            "response_type": "explanation",
            "response": "Photosynthesis is how plants make food using sunlight.",
            "error": None,
        }
        report = evaluate_ai_response(
            question="కిరణజన్య సంయోగక్రియ అంటే ఏమిటి?",
            response_payload=payload,
        )
        self.assertFalse(report["overall_pass"])
        self.assertFalse(report["language_consistent"])
        self.assertEqual(report["language_reason"], "missing_telugu_script")

    def test_benchmark_questions_defined(self) -> None:
        self.assertGreaterEqual(len(REPRESENTATIVE_BENCHMARK_QUESTIONS), 4)


if __name__ == "__main__":
    unittest.main()
