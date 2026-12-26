"""Benchmark, offline revision notes, and multi-hop learning-path tests for Round 4."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from ai.analytics import analyze_learning_session
from ai.evaluation import check_repeated_consistency, run_round4_benchmarks
from ai.personalisation import generate_learning_path, generate_offline_revision_notes

LESSONS_PATH = Path(__file__).resolve().parent.parent / "data" / "class8_sample_lessons.json"


class TestRound4BenchmarksAndRevisionNotes(unittest.TestCase):
    """Verify offline revision notes across all 8 lessons and Round 4 benchmarks."""

    def test_offline_revision_notes_generated_for_all_lessons_and_languages(self) -> None:
        lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
        self.assertEqual(len(lessons), 8)

        for lesson in lessons:
            for lang in ("te", "en", "bilingual"):
                with self.subTest(lesson=lesson["id"], language=lang):
                    notes = generate_offline_revision_notes(lesson, language=lang)
                    self.assertFalse(notes["is_generative"])
                    self.assertEqual(notes["source"], "local_content")
                    self.assertGreaterEqual(len(notes["key_concepts"]), 1)
                    self.assertGreaterEqual(len(notes["important_points"]), 1)
                    self.assertGreaterEqual(len(notes["important_definitions"]), 1)

    def test_invalid_lesson_rejected_by_revision_notes(self) -> None:
        with self.assertRaises(ValueError):
            generate_offline_revision_notes({})

    def test_multi_hop_learning_path_and_session_summary(self) -> None:
        lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
        path = generate_learning_path(
            progress_records=[
                {"lesson_id": "BIO001", "status": "completed"},
                {"lesson_id": "BIO002", "status": "in_progress"},
            ],
            quiz_attempts=[
                {"lesson_id": "BIO002", "topic": "Microorganisms", "score": 2, "total_questions": 5, "incorrect_topics": ["Microorganisms"]},
                {"lesson_id": "BIO002", "topic": "Microorganisms", "score": 2, "total_questions": 5, "incorrect_topics": ["Microorganisms"]},
            ],
            current_lesson="BIO002",
            available_lessons=lessons,
            lesson_dependencies={"CHEM001": ["BIO002"]},
            learning_goal="Master Class 8 Science",
        )
        self.assertEqual(path["learning_goal"], "Master Class 8 Science")
        self.assertEqual(path["suggested_difficulty"], "easy")
        self.assertIn("BIO002", path["lessons_to_revisit"])
        self.assertFalse(any(n["lesson_id"] == "CHEM001" for n in path["next_topics"]))

        session = analyze_learning_session(
            {
                "concepts_studied": ["Microorganisms", "Exponents"],
                "questions_asked": ["What is Lactobacillus?", "Explain a^m x a^n"],
                "topics_revised": ["Microorganisms"],
                "lessons_completed": ["BIO001"],
                "quiz_results": [{"topic": "Exponents", "score": 5, "total_questions": 5}],
                "mistakes": [{"topic": "Microorganisms"}],
            }
        )
        self.assertEqual(session["questions_asked_count"], 2)
        self.assertIn("Exponents", session["concepts_understood"])
        self.assertIn("Microorganisms", session["areas_needing_practice"])

    def test_round4_benchmarks_and_consistency_checker(self) -> None:
        bench = run_round4_benchmarks()
        self.assertEqual(bench["dataset_summary"]["failed"], 0)
        self.assertEqual(bench["dataset_summary"]["pass_rate_percent"], 100.0)
        self.assertGreaterEqual(bench["elapsed_ms"], 0.0)

        mismatch = check_repeated_consistency(
            [
                {"success": True, "language": "te", "response": "కణం"},
                {"success": True, "language": "en", "response": "Cell"},
            ]
        )
        self.assertFalse(mismatch["consistent"])


if __name__ == "__main__":
    unittest.main()
