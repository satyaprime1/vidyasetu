"""Unit tests for VidyaSetu reusable quiz question bank."""

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")

REQUIRED_QUESTION_FIELDS = (
    "questionId",
    "lessonId",
    "translationGroupId",
    "grade",
    "subject",
    "topic",
    "language",
    "languageCode",
    "difficulty",
    "type",
    "question",
    "options",
    "correctAnswerIndex",
    "correctAnswer",
    "explanation",
    "isIllustrativeSample",
    "offlineReady",
)


class TestQuizData(unittest.TestCase):
    """Verify structure, references, answers, and bilingual coverage of sample_data/quizzes.json."""

    @classmethod
    def setUpClass(cls):
        cls.quiz_data = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
        cls.questions = cls.quiz_data["questions"]
        lessons_data = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        cls.lessons_by_id = {lesson["lessonId"]: lesson for lesson in lessons_data["lessons"]}

    def test_quiz_json_loads_successfully(self):
        self.assertIsInstance(self.quiz_data, dict)
        self.assertIn("questions", self.quiz_data)
        self.assertGreaterEqual(len(self.questions), 20)
        self.assertTrue(self.quiz_data["isIllustrativeSample"])
        self.assertTrue(self.quiz_data["offlineReady"])
        self.assertEqual(self.quiz_data["externalDependencies"], [])

    def test_all_question_ids_are_unique(self):
        question_ids = [q["questionId"] for q in self.questions]
        self.assertEqual(len(question_ids), len(set(question_ids)))

    def test_every_question_has_four_options(self):
        for q in self.questions:
            self.assertEqual(len(q["options"]), 4, f"{q['questionId']} must have 4 options.")
            for opt in q["options"]:
                self.assertTrue(isinstance(opt, str) and opt.strip())

    def test_every_question_has_valid_answer(self):
        for q in self.questions:
            idx = q["correctAnswerIndex"]
            self.assertIn(idx, range(4), f"Invalid index in {q['questionId']}")
            self.assertEqual(q["correctAnswer"], q["options"][idx])

    def test_all_lesson_references_exist(self):
        for q in self.questions:
            lesson_id = q["lessonId"]
            self.assertIn(lesson_id, self.lessons_by_id, f"Missing lesson {lesson_id}")
            self.assertEqual(
                q["languageCode"],
                self.lessons_by_id[lesson_id]["languageCode"],
                f"Language mismatch for {q['questionId']} -> {lesson_id}",
            )

    def test_english_and_telugu_questions_are_available(self):
        en_questions = [q for q in self.questions if q["languageCode"] == "en"]
        te_questions = [q for q in self.questions if q["languageCode"] == "te"]
        self.assertGreater(len(en_questions), 0)
        self.assertGreater(len(te_questions), 0)
        for q in te_questions:
            self.assertEqual(q["language"], "Telugu")
            self.assertIsNotNone(TELUGU_UNICODE_RE.search(q["question"]))
            self.assertIsNotNone(TELUGU_UNICODE_RE.search(q["explanation"]))

    def test_required_fields_and_difficulties_present(self):
        difficulties = set()
        for q in self.questions:
            for field in REQUIRED_QUESTION_FIELDS:
                self.assertIn(field, q, f"Missing '{field}' in {q.get('questionId')}")
            self.assertTrue(q["question"].strip())
            self.assertTrue(q["correctAnswer"].strip())
            difficulties.add(q["difficulty"])
        self.assertEqual(difficulties, {"easy", "medium", "challenging"})

    def test_explanations_are_not_empty(self):
        for q in self.questions:
            self.assertIsInstance(q["explanation"], str)
            self.assertTrue(q["explanation"].strip(), f"Empty explanation in {q['questionId']}")


if __name__ == "__main__":
    unittest.main()
