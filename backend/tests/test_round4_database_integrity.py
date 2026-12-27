"""Round 4 tests for SQLite database integrity, migrations, and rollback safety."""

import json
import os
import sqlite3
import tempfile
import unittest
from app import create_app
from database import db_session, db_transaction, init_db
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestRound4DatabaseIntegrity(unittest.TestCase):
    """Verify Round 4 additive migrations, FK enforcement, and rollback safety."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r4_db.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path, "RATE_LIMIT_ENABLED": False}
        )
        self.client = make_authenticated_client(self.app)
        with db_transaction(self.db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');")
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'Q1?', ?, 'A');",
                (json.dumps(["A", "B"]),),
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_migration_repeatability_and_round4_columns(self):
        init_db(self.db_path)
        init_db(self.db_path)
        with db_session(self.db_path) as conn:
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(activity_events);").fetchall()}
            for required in (
                "payload_hash",
                "lifecycle_state",
                "processing_attempts",
                "received_at",
                "last_attempt_at",
                "processed_at",
                "last_error_code",
            ):
                self.assertIn(required, cols)

            indexes = {
                r["name"]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='activity_events';"
                ).fetchall()
            }
            self.assertIn("idx_activity_events_lifecycle", indexes)

    def test_failed_progress_and_failed_quiz_leave_no_partial_records(self):
        bad_prog = self.client.post(
            "/api/progress",
            json={"student_id": "stu_x", "lesson_id": 999, "status": "completed"},
        )
        self.assertEqual(bad_prog.status_code, 404)

        bad_quiz = self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_x", "quiz_id": 1, "answers": {"1": "INVALID"}},
        )
        self.assertEqual(bad_quiz.status_code, 400)

        with db_session(self.db_path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM learning_progress;").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM quiz_attempts;").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM quiz_responses;").fetchone()[0], 0)

    def test_foreign_key_violation_rolls_back_transaction(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with db_transaction(self.db_path, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct) "
                    "VALUES (9999, 1, 'A', 1);"
                )


if __name__ == "__main__":
    unittest.main()
