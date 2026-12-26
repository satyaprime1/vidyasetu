"""Round 3 Lesson & Quiz API contract smoke tests (pure local fixtures & mocks).

Validates expected JSON response shapes for GET /api/lessons,
GET /api/lessons/:id (including 404 error payloads), bilingual search/filter
behavior, quiz submission scoring (correct, wrong, null/unanswered, duplicate),
and English/Telugu schema consistency without running or modifying Flask code.
"""

import json
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"


def schema_signature(value):
    """Return a recursive key-and-type signature for schema comparison."""
    if isinstance(value, dict):
        return {k: schema_signature(v) for k, v in sorted(value.items())}
    if isinstance(value, list):
        return [schema_signature(value[0])] if value else []
    return type(value).__name__


class MockLessonAndQuizApi:
    """In-memory contract harness modeling expected Flask JSON responses."""

    def __init__(self, lessons, questions):
        self.lessons = lessons
        self.lessons_by_id = {l["lessonId"]: l for l in lessons}
        self.questions_by_id = {q["questionId"]: q for q in questions}
        self.seen_submission_ids = set()

    def get_lessons(self, search=None, language_code=None):
        """Simulate GET /api/lessons with optional case-insensitive search & language filter."""
        results = self.lessons
        if language_code:
            results = [l for l in results if l["languageCode"] == language_code]
        if search and search.strip():
            needle = search.strip().casefold()
            results = [
                l
                for l in results
                if needle in l["title"].casefold() or needle in l["topic"].casefold()
            ]
        return 200, {"count": len(results), "lessons": results}

    def get_lesson_by_id(self, lesson_id):
        """Simulate GET /api/lessons/:id, returning 404 contract when missing."""
        if not isinstance(lesson_id, str) or lesson_id not in self.lessons_by_id:
            return 404, {"error": "Lesson not found", "lessonId": lesson_id}
        return 200, {"lesson": self.lessons_by_id[lesson_id]}

    def submit_quiz(self, submission):
        """Simulate POST quiz submission scoring and duplicate submission detection."""
        sub_id = submission.get("submissionId")
        if not isinstance(sub_id, str) or not sub_id.strip():
            return 400, {"error": "Missing submissionId"}
        if sub_id in self.seen_submission_ids:
            return 200, {"submissionId": sub_id, "duplicate": True, "recorded": False}
        self.seen_submission_ids.add(sub_id)

        answers = submission.get("answers", [])
        total = len(answers)
        correct = 0
        unanswered = 0
        seen_q_ids = set()
        breakdown = []

        for item in answers:
            q_id = item.get("questionId")
            if q_id in seen_q_ids:
                return 400, {"error": "Duplicate questionId in submission", "questionId": q_id}
            seen_q_ids.add(q_id)
            selected = item.get("selectedIndex")
            q = self.questions_by_id.get(q_id)
            if q is None:
                return 400, {"error": "Unknown questionId", "questionId": q_id}
            if selected is None:
                unanswered += 1
                is_correct = False
            else:
                is_correct = selected == q["correctAnswerIndex"]
                if is_correct:
                    correct += 1
            breakdown.append(
                {
                    "questionId": q_id,
                    "isCorrect": is_correct,
                    "correctAnswerIndex": q["correctAnswerIndex"],
                    "explanation": q["explanation"],
                }
            )

        return 200, {
            "submissionId": sub_id,
            "duplicate": False,
            "recorded": True,
            "score": correct,
            "total": total,
            "unanswered": unanswered,
            "breakdown": breakdown,
        }


class TestLessonAndQuizContracts(unittest.TestCase):
    """Smoke tests for Lesson & Quiz API contracts against local sample data."""

    @classmethod
    def setUpClass(cls):
        lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        quizzes_doc = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
        cls.lessons = lessons_doc["lessons"]
        cls.questions = quizzes_doc["questions"]
        cls.api = MockLessonAndQuizApi(cls.lessons, cls.questions)

    def test_get_lessons_response_shape(self):
        status, body = self.api.get_lessons()
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], len(self.lessons))
        self.assertIsInstance(body["lessons"], list)
        self.assertGreaterEqual(body["count"], 10)

    def test_get_lesson_by_id_found_and_missing_404(self):
        status_ok, body_ok = self.api.get_lesson_by_id("SCI-G8-EN-001")
        self.assertEqual(status_ok, 200)
        self.assertEqual(body_ok["lesson"]["lessonId"], "SCI-G8-EN-001")

        status_404, body_404 = self.api.get_lesson_by_id("INVALID-LESSON-404")
        self.assertEqual(status_404, 404)
        self.assertEqual(body_404["error"], "Lesson not found")
        self.assertEqual(body_404["lessonId"], "INVALID-LESSON-404")

    def test_case_insensitive_bilingual_search_and_language_filter(self):
        status_en, body_en = self.api.get_lessons(search="LINEAR")
        self.assertEqual(status_en, 200)
        ids_en = {l["lessonId"] for l in body_en["lessons"]}
        self.assertIn("MATH-G8-EN-001", ids_en)
        self.assertIn("MATH-G8-TE-001", ids_en)

        status_te, body_te = self.api.get_lessons(search="కిరణజన్య", language_code="te")
        self.assertEqual(status_te, 200)
        ids_te = {l["lessonId"] for l in body_te["lessons"]}
        self.assertEqual(ids_te, {"SCI-G8-TE-001", "SCI-G8-TE-002"})

        status_empty, body_empty = self.api.get_lessons(search="   ")
        self.assertEqual(status_empty, 200)
        self.assertEqual(body_empty["count"], len(self.lessons))

        status_none, body_none = self.api.get_lessons(search="xyznonexistent")
        self.assertEqual(status_none, 200)
        self.assertEqual(body_none["count"], 0)
        self.assertEqual(body_none["lessons"], [])

    def test_quiz_scoring_all_correct_and_all_wrong(self):
        q1, q2, q3 = self.questions[0], self.questions[1], self.questions[2]
        st_all, res_all = self.api.submit_quiz(
            {
                "submissionId": "sub-r3-all-correct",
                "answers": [
                    {"questionId": q1["questionId"], "selectedIndex": q1["correctAnswerIndex"]},
                    {"questionId": q2["questionId"], "selectedIndex": q2["correctAnswerIndex"]},
                    {"questionId": q3["questionId"], "selectedIndex": q3["correctAnswerIndex"]},
                ],
            }
        )
        self.assertEqual(st_all, 200)
        self.assertEqual(res_all["score"], 3)

        st_wrong, res_wrong = self.api.submit_quiz(
            {
                "submissionId": "sub-r3-all-wrong",
                "answers": [
                    {"questionId": q1["questionId"], "selectedIndex": (q1["correctAnswerIndex"] + 1) % 4},
                    {"questionId": q2["questionId"], "selectedIndex": (q2["correctAnswerIndex"] + 1) % 4},
                    {"questionId": q3["questionId"], "selectedIndex": (q3["correctAnswerIndex"] + 1) % 4},
                ],
            }
        )
        self.assertEqual(st_wrong, 200)
        self.assertEqual(res_wrong["score"], 0)

    def test_duplicate_question_id_in_single_submission_rejected(self):
        q1 = self.questions[0]
        st, body = self.api.submit_quiz(
            {
                "submissionId": "sub-r3-dup-q",
                "answers": [
                    {"questionId": q1["questionId"], "selectedIndex": q1["correctAnswerIndex"]},
                    {"questionId": q1["questionId"], "selectedIndex": q1["correctAnswerIndex"]},
                ],
            }
        )
        self.assertEqual(st, 400)
        self.assertEqual(body["error"], "Duplicate questionId in submission")

    def test_quiz_scoring_correct_wrong_unanswered_and_duplicate(self):
        q1, q2, q3 = self.questions[0], self.questions[1], self.questions[2]
        wrong_idx = (q2["correctAnswerIndex"] + 1) % 4
        payload = {
            "submissionId": "sub-r3-001",
            "answers": [
                {"questionId": q1["questionId"], "selectedIndex": q1["correctAnswerIndex"]},
                {"questionId": q2["questionId"], "selectedIndex": wrong_idx},
                {"questionId": q3["questionId"], "selectedIndex": None},
            ],
        }
        status, res = self.api.submit_quiz(payload)
        self.assertEqual(status, 200)
        self.assertFalse(res["duplicate"])
        self.assertTrue(res["recorded"])
        self.assertEqual(res["score"], 1)
        self.assertEqual(res["total"], 3)
        self.assertEqual(res["unanswered"], 1)
        self.assertEqual(len(res["breakdown"]), 3)

        # Duplicate submission with the same submissionId must not re-record.
        dup_status, dup_res = self.api.submit_quiz(payload)
        self.assertEqual(dup_status, 200)
        self.assertTrue(dup_res["duplicate"])
        self.assertFalse(dup_res["recorded"])

    def test_english_and_telugu_items_have_consistent_schemas(self):
        en_lessons = [l for l in self.lessons if l["languageCode"] == "en"]
        te_lessons = [l for l in self.lessons if l["languageCode"] == "te"]
        self.assertEqual(len(en_lessons), len(te_lessons))
        base_lesson_schema = schema_signature(en_lessons[0])
        for lesson in self.lessons:
            self.assertEqual(schema_signature(lesson), base_lesson_schema)

        en_questions = [q for q in self.questions if q["languageCode"] == "en"]
        te_questions = [q for q in self.questions if q["languageCode"] == "te"]
        self.assertEqual(len(en_questions), len(te_questions))
        base_quiz_schema = schema_signature(en_questions[0])
        for q in self.questions:
            self.assertEqual(schema_signature(q), base_quiz_schema)


if __name__ == "__main__":
    unittest.main()
