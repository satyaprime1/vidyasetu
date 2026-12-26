"""Unit tests for structured quiz generation, validation, and adaptive recommendations."""

from __future__ import annotations

import json
import unittest

from ai.adaptive_engine import analyze_student_performance
from ai.quiz_generator import (
    build_adaptive_quiz_prompt,
    get_offline_quiz,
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

    def test_adaptive_engine_detects_improvement_and_offline_quiz_hides_answers(self) -> None:
        analysis = analyze_student_performance(
            progress_records=[{"lesson_id": "MATH01", "status": "in_progress"}],
            quiz_attempts=[
                {"lesson_id": "MATH01", "score": 2, "total_questions": 5, "incorrect_topics": ["Linear Equations"]},
                {"lesson_id": "MATH01", "score": 4, "total_questions": 5, "incorrect_topics": ["Linear Equations"]},
            ],
        )
        self.assertIn("MATH01", analysis["recently_improved_topics"])
        self.assertIn("Linear Equations", analysis["repeatedly_incorrect_topics"])
        self.assertTrue(any("Linear Equations" in s for s in analysis["suggestions"]))

        prompt = build_adaptive_quiz_prompt(topic="", quiz_type="revision_quiz", quiz_attempts=[
            {"lesson_id": "MATH01", "score": 1, "total_questions": 5, "incorrect_topics": ["Linear Equations"]},
            {"lesson_id": "MATH01", "score": 1, "total_questions": 5, "incorrect_topics": ["Linear Equations"]},
        ])
        self.assertIn("Linear Equations", prompt)
        self.assertIn("easy", prompt)

        offline_quiz = get_offline_quiz("friction", assessment_mode=True)
        self.assertEqual(len(offline_quiz), 1)
        self.assertIn("question_id", offline_quiz[0])
        self.assertNotIn("correct_answer", offline_quiz[0])

    def test_rejects_duplicate_questions_and_supports_numerical_type(self) -> None:
        dup_json = json.dumps(
            [
                {
                    "question": "What is force?",
                    "options": ["Push/pull", "Mass", "Time", "Speed"],
                    "correct_answer": "Push/pull",
                    "explanation": "Force is a push or pull.",
                    "difficulty": "easy",
                    "topic": "Force",
                },
                {
                    "question": "what   is force?",
                    "options": ["Push/pull", "Mass", "Time", "Speed"],
                    "correct_answer": "Push/pull",
                    "explanation": "Force is a push or pull.",
                    "difficulty": "easy",
                    "topic": "Force",
                },
            ]
        )
        with self.assertRaises(ValueError):
            parse_practice_questions(dup_json)

        num_prompt = build_adaptive_quiz_prompt(topic="Pressure", difficulty="challenging", quiz_type="numerical", count=2)
        self.assertIn("numerical", num_prompt)
        self.assertIn("challenging", num_prompt)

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
