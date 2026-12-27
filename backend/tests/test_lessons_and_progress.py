"""Tests for Lesson APIs and Progress API."""

import json
import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestLessonsAndProgress(unittest.TestCase):
    """Verify /api/lessons, /api/lessons/<id>, and /api/progress."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_lessons_progress.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = make_authenticated_client(self.app)
        self._seed_lessons_and_quiz()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_lessons_and_quiz(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO lessons (
                        lesson_code, subject, grade, title, telugu_title,
                        summary, content_en, content_te
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        "SCI-8-01",
                        "Science",
                        "Class 8",
                        "Force and Pressure",
                        "బలం మరియు పీడనం",
                        "Basics of force and pressure.",
                        "Force is a push or pull.",
                        "బలం అంటే తోయడం లేదా లాగడం.",
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO lessons (
                        lesson_code, subject, grade, title, telugu_title,
                        summary, content_en, content_te
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        "MATH-8-01",
                        "Mathematics",
                        "Class 8",
                        "Linear Equations",
                        None,
                        "One-variable equations.",
                        "An equation has an equals sign.",
                        None,
                    ),
                )
                conn.execute(
                    "INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');"
                )
                conn.execute(
                    """
                    INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option)
                    VALUES (1, 'What is SI unit of force?', ?, 'Newton');
                    """,
                    (json.dumps(["Newton", "Joule", "Watt", "Pascal"]),),
                )
        finally:
            conn.close()

    def test_list_lessons_and_filtering(self):
        res = self.client.get("/api/lessons")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(len(body["lessons"]), 2)
        self.assertEqual(body["lessons"][0]["language"], "bilingual")
        self.assertTrue(body["lessons"][0]["content_available"]["te"])
        self.assertEqual(body["lessons"][1]["language"], "en")
        self.assertFalse(body["lessons"][1]["content_available"]["te"])

        filtered = self.client.get("/api/lessons?subject=Science&class=Class%208")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.get_json()["lessons"]), 1)
        self.assertEqual(filtered.get_json()["lessons"][0]["title"], "Force and Pressure")

    def test_list_lessons_invalid_query_params(self):
        bad_param = self.client.get("/api/lessons?unknown=1")
        self.assertEqual(bad_param.status_code, 400)

        empty_subject = self.client.get("/api/lessons?subject=")
        self.assertEqual(empty_subject.status_code, 400)

    def test_get_lesson_detail_valid_invalid_and_missing(self):
        res = self.client.get("/api/lessons/1")
        self.assertEqual(res.status_code, 200)
        lesson = res.get_json()["lesson"]
        self.assertEqual(lesson["title"], "Force and Pressure")
        self.assertIsNotNone(lesson["quiz"])
        self.assertNotIn("correct_option", lesson["quiz"]["questions"][0])

        invalid_res = self.client.get("/api/lessons/abc")
        self.assertEqual(invalid_res.status_code, 400)

        missing_res = self.client.get("/api/lessons/999")
        self.assertEqual(missing_res.status_code, 404)

    def test_post_progress_valid_and_untrusted_score_ignored(self):
        # Submit a server-graded quiz first (0/1 correct -> 0.0%)
        quiz_res = self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_1",
                "quiz_id": 1,
                "answers": {"1": "Joule"},
            },
        )
        self.assertEqual(quiz_res.status_code, 201)

        # Client sends an untrusted quiz_score=100, backend must use server-graded 0.0
        prog_res = self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_1",
                "lesson_id": 1,
                "status": "completed",
                "completion_percent": 100,
                "quiz_score": 100,
                "activity_timestamp": "2026-12-26T12:00:00Z",
            },
        )
        self.assertEqual(prog_res.status_code, 200)
        progress = prog_res.get_json()["progress"]
        self.assertEqual(progress["status"], "completed")
        self.assertEqual(progress["verified_quiz_score"], 0.0)
        self.assertIsNotNone(progress["verified_quiz_attempt_id"])
        self.assertEqual(progress["activity_timestamp"], "2026-12-26T12:00:00Z")

        # Confirm activity_timestamp is persisted in SQLite learning_progress.last_accessed_at
        conn = get_db_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT last_accessed_at FROM learning_progress WHERE student_id = ? AND lesson_id = ?;",
                ("stu_1", 1),
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row["last_accessed_at"], "2026-12-26T12:00:00Z")
        finally:
            conn.close()

    def test_post_progress_validation_and_missing_lesson(self):
        bad_status = self.client.post(
            "/api/progress",
            json={"student_id": "stu_1", "lesson_id": 1, "status": "done"},
        )
        self.assertEqual(bad_status.status_code, 400)

        bad_percent = self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_1",
                "lesson_id": 1,
                "status": "in_progress",
                "completion_percent": 150,
            },
        )
        self.assertEqual(bad_percent.status_code, 400)

        missing_lesson = self.client.post(
            "/api/progress",
            json={"student_id": "stu_1", "lesson_id": 999, "status": "in_progress"},
        )
        self.assertEqual(missing_lesson.status_code, 404)

    def test_post_progress_invalid_activity_timestamp(self):
        bad_ts_str = self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_1",
                "lesson_id": 1,
                "status": "in_progress",
                "activity_timestamp": "not-an-iso-timestamp",
            },
        )
        self.assertEqual(bad_ts_str.status_code, 400)

        bad_ts_type = self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_1",
                "lesson_id": 1,
                "status": "in_progress",
                "activity_timestamp": 12345,
            },
        )
        self.assertEqual(bad_ts_type.status_code, 400)


if __name__ == "__main__":
    unittest.main()
