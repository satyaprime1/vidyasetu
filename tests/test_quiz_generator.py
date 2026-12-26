"""Unit tests for structured quiz generation, validation, and adaptive recommendations."""

from __future__ import annotations

import json
import unittest

from ai.quiz_generator import (
    grade_quiz_attempt,
    parse_practice_questions,
    recommend_revision_topics,
)
from ai.response_validator import (
    validate_concept_explanation,
    validate_revision_notes,
    validate_step_by_step,
)


class TestQuizGeneratorAndValidation(unittest.TestCase):
    """Verify MCQ validation, assessment mode, grading, and revision recommendations."""

    def _sample_mcqs(self) -> str:
        return json.dumps(
            [
                {
                    "question": "Which organelle is known as the powerhouse of the cell?",
                    "options": ["Nucleus", "Mitochondria", "Ribosome", "Vacuole"],
                    "correct_answer": "Mitochondria",
                    "explanation": "Mitochondria release energy needed by the cell.",
                    "difficulty": "easy",
                    "topic": "Cell Structure",
                }
            ]
        )

    def test_parses_and_validates_four_option_mcq(self) -> None:
        questions = parse_practice_questions(self._sample_mcqs(), assessment_mode=False)
        self.assertEqual(len(questions), 1)
        self.assertEqual(len(questions[0]["options"]), 4)
        self.assertEqual(questions[0]["correct_answer"], "Mitochondria")

    def test_assessment_mode_hides_answers_before_submission(self) -> None:
        questions = parse_practice_questions(self._sample_mcqs(), assessment_mode=True)
        self.assertNotIn("correct_answer", questions[0])
        self.assertNotIn("explanation", questions[0])

    def test_rejects_invalid_option_count_or_bad_answer(self) -> None:
        bad_json = json.dumps(
            [
                {
                    "question": "Test?",
                    "options": ["A", "B", "C"],
                    "correct_answer": "A",
                    "explanation": "Exp",
                    "difficulty": "easy",
                    "topic": "Force",
                }
            ]
        )
        with self.assertRaises(ValueError):
            parse_practice_questions(bad_json)

    def test_local_quiz_grading(self) -> None:
        questions = parse_practice_questions(self._sample_mcqs())
        graded = grade_quiz_attempt(questions, {0: "Mitochondria"})
        self.assertEqual(graded["score"], 1)
        self.assertEqual(graded["score_percent"], 100.0)
        self.assertTrue(graded["results"][0]["is_correct"])

    def test_adaptive_revision_recommendations_use_only_actual_data(self) -> None:
        recs = recommend_revision_topics(
            progress_records=[
                {"lesson_id": "BIO001", "status": "completed"},
                {"lesson_id": "PHY002", "status": "in_progress"},
            ],
            quiz_attempts=[
                {"lesson_id": "BIO001", "score": 2, "total_questions": 5, "incorrect_topics": ["Chloroplast"]},
                {"lesson_id": "BIO001", "score": 3, "total_questions": 5, "incorrect_topics": ["Chloroplast"]},
            ],
        )
        self.assertEqual(recs["incomplete_lessons"], ["PHY002"])
        self.assertEqual(recs["low_score_lessons"], ["BIO001"])
        self.assertEqual(recs["repeated_difficulty_topics"], ["Chloroplast"])

    def test_revision_notes_and_step_by_step_validators(self) -> None:
        notes = validate_revision_notes(
            {
                "chapter_summary": "Summary",
                "important_definitions": ["Cell: basic unit"],
                "key_concepts": ["Plant vs Animal cell"],
                "important_points": ["Cell wall is in plants"],
                "quick_revision": "Review diagrams",
            }
        )
        self.assertEqual(notes["chapter_summary"], "Summary")

        steps = validate_step_by_step(
            {
                "problem_understanding": "Find pressure",
                "solution_steps": ["P = F / A", "P = 20 / 4"],
                "final_answer": "5 Pa",
                "explanation": "Pressure equals force divided by area.",
            }
        )
        self.assertEqual(steps["final_answer"], "5 Pa")

    def test_concept_explanation_validator(self) -> None:
        exp = validate_concept_explanation(
            {
                "topic": "Friction",
                "simple_explanation": "A force that opposes motion.",
                "real_life_example": "Brakes stopping a bicycle.",
                "key_points": ["Acts between surfaces in contact"],
                "summary": "Friction slows down moving objects.",
            }
        )
        self.assertEqual(exp["topic"], "Friction")
        with self.assertRaises(ValueError):
            validate_concept_explanation({"topic": "Friction"})


if __name__ == "__main__":
    unittest.main()
