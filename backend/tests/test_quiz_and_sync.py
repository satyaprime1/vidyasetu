"""Tests for Server-Graded Quiz Submission and Conflict-Safe Sync APIs."""

import json
import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestQuizAndSync(unittest.TestCase):
    """Verify /api/quiz/submit and /api/sync."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_quiz_sync.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = make_authenticated_client(self.app)
        self._seed_quiz_data()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_quiz_data(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO lessons (lesson_code, subject, grade, title, content_en)
                    VALUES ('SCI-8-01', 'Science', 'Class 8', 'Force and Pressure', 'Content');
                    """
                )
                conn.execute(
                    "INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');"
                )
                conn.execute(
                    """
                    INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option)
                    VALUES (1, 'Q1?', ?, 'A');
                    """,
                    (json.dumps(["A", "B", "C"]),),
                )
                conn.execute(
                    """
                    INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option)
                    VALUES (1, 'Q2?', ?, 'B');
                    """,
                    (json.dumps(["A", "B", "C"]),),
                )
        finally:
            conn.close()

    def test_quiz_submit_server_scoring_and_persistence(self):
        res = self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_101",
                "quiz_id": 1,
                "score": 999,
                "answers": {"1": "A", "2": "C"},
                "sync_event_id": "quiz_evt_1",
            },
        )
        self.assertEqual(res.status_code, 201)
        attempt = res.get_json()["attempt"]
        self.assertEqual(attempt["score"], 1)
        self.assertEqual(attempt["total_questions"], 2)
        self.assertEqual(attempt["percentage"], 50.0)

        # Duplicate sync_event_id is idempotent
        dup_res = self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_101",
                "quiz_id": 1,
                "answers": {"1": "A", "2": "C"},
                "sync_event_id": "quiz_evt_1",
            },
        )
        self.assertEqual(dup_res.status_code, 200)
        self.assertTrue(dup_res.get_json()["duplicate_submission"])

    def test_quiz_submit_validation_errors(self):
        missing_q = self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_101", "quiz_id": 1, "answers": {"1": "A"}},
        )
        self.assertEqual(missing_q.status_code, 400)

        invalid_opt = self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_101",
                "quiz_id": 1,
                "answers": {"1": "Z", "2": "B"},
            },
        )
        self.assertEqual(invalid_opt.status_code, 400)

        missing_quiz = self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_101",
                "quiz_id": 99,
                "answers": {"1": "A", "2": "B"},
            },
        )
        self.assertEqual(missing_quiz.status_code, 404)

    def test_sync_batch_duplicates_and_partial_failure_isolation(self):
        batch_1 = {
            "student_id": "stu_101",
            "events": [
                {
                    "event_id": "evt_1",
                    "event_type": "lesson_progress",
                    "entity_type": "learning_progress",
                    "entity_id": "1",
                    "payload": {"lesson_id": 1, "status": "in_progress", "completion_percent": 40},
                    "client_timestamp": "2026-12-26T10:00:00Z",
                },
                {
                    "event_id": "evt_bad_lesson",
                    "event_type": "lesson_progress",
                    "entity_type": "learning_progress",
                    "entity_id": "999",
                    "payload": {"lesson_id": 999, "status": "completed", "completion_percent": 100},
                    "client_timestamp": "2026-12-26T10:05:00Z",
                },
            ],
        }
        res_1 = self.client.post("/api/sync", json=batch_1)
        self.assertEqual(res_1.status_code, 200)
        body_1 = res_1.get_json()
        self.assertEqual(body_1["status"], "partial")
        self.assertEqual(body_1["applied_event_ids"], ["evt_1"])
        self.assertEqual(len(body_1["rejected_events"]), 1)
        self.assertEqual(body_1["rejected_events"][0]["event_id"], "evt_bad_lesson")

        # Verify rejected event did NOT leave partial data in activity_events
        conn = get_db_connection(self.db_path)
        try:
            count = conn.execute("SELECT COUNT(*) AS cnt FROM activity_events;").fetchone()["cnt"]
            self.assertEqual(count, 1)
        finally:
            conn.close()

        # Re-submitting evt_1 must be skipped as duplicate without creating duplicate rows
        res_2 = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_101",
                "events": [batch_1["events"][0]],
            },
        )
        self.assertEqual(res_2.status_code, 200)
        self.assertEqual(res_2.get_json()["skipped_duplicate_ids"], ["evt_1"])
        self.assertEqual(res_2.get_json()["applied_event_ids"], [])

    def test_sync_all_invalid_events_returns_400(self):
        res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_101",
                "events": [{"event_id": "", "entity_type": "invalid"}],
            },
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.get_json()["status"], "error")


if __name__ == "__main__":
    unittest.main()
