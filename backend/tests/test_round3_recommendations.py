"""Round 3 tests for Adaptive Learning Recommendations API."""

import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestRound3Recommendations(unittest.TestCase):
    """Verify /api/recommendations prioritization, empty history, and consistency."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r3_recs.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = make_authenticated_client(self.app)
        self._seed_lessons_and_quizzes()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_lessons_and_quizzes(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
                )
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('MATH-1', 'Mathematics', 'Class 8', 'Algebra', 'Algebra content');"
                )
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('ENG-1', 'English', 'Class 8', 'Grammar', 'Grammar content');"
                )
        finally:
            conn.close()

        self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 1,
                "questions": [
                    {"question_text": "Q1", "options": ["A", "B"], "correct_answer": "A"},
                    {"question_text": "Q2", "options": ["A", "B"], "correct_answer": "B"},
                ],
            },
        )
        self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 3,
                "questions": [
                    {"question_text": "Q3", "options": ["A", "B"], "correct_answer": "A"},
                ],
            },
        )

    def test_no_activity_student_receives_starter_recommendations(self):
        res = self.client.get("/api/recommendations?student_id=brand_new")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertFalse(body["has_history"])
        self.assertEqual(len(body["recommendations"]), 3)
        self.assertEqual(body["recommendations"][0]["priority"], "low")

    def test_repeated_incorrect_answers_and_incomplete_lessons_ranking(self):
        # Student fails lesson 1 quiz twice (repeated incorrect answers -> high priority)
        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_rec", "quiz_id": 1, "answers": {"1": "B", "2": "A"}},
        )
        # Student completes lesson 3 with 100% -> should NOT be recommended
        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_rec", "quiz_id": 2, "answers": {"3": "A"}},
        )
        self.client.post(
            "/api/progress",
            json={"student_id": "stu_rec", "lesson_id": 3, "status": "completed"},
        )
        # Student has lesson 2 in progress -> medium priority
        self.client.post(
            "/api/progress",
            json={"student_id": "stu_rec", "lesson_id": 2, "status": "in_progress", "completion_percent": 40},
        )

        res1 = self.client.get("/api/recommendations?student_id=stu_rec")
        res2 = self.client.get("/api/recommendations?student_id=stu_rec")
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res1.get_json(), res2.get_json())

        recs = res1.get_json()["recommendations"]
        # Lesson 3 (completed + 100%) excluded; Lesson 1 is high; Lesson 2 is medium
        self.assertEqual([r["lesson_id"] for r in recs], [1, 2])
        self.assertEqual(recs[0]["priority"], "high")
        self.assertEqual(recs[0]["incorrect_count"], 2)
        self.assertEqual(recs[1]["priority"], "medium")


if __name__ == "__main__":
    unittest.main()
