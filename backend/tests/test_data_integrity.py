"""Tests for the Learning Data Integrity Audit Engine."""

import json
import os
import sqlite3
import tempfile
import unittest
from app import create_app
from database import db_session, db_transaction
from services.data_integrity import run_integrity_audit
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestDataIntegrityEngine(unittest.TestCase):
    """Verify all A-E SQLite integrity checks and audit persistence."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_integrity.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "RATE_LIMIT_ENABLED": False,
            }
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
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'Q2?', ?, 'B');",
                (json.dumps(["A", "B"]),),
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_healthy_database_and_repeated_audit_execution(self):
        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_ok", "quiz_id": 1, "answers": {"1": "A", "2": "B"}},
        )
        self.client.post(
            "/api/progress",
            json={"student_id": "stu_ok", "lesson_id": 1, "status": "completed"},
        )

        r1 = run_integrity_audit(self.db_path, persist=True)
        r2 = run_integrity_audit(self.db_path, persist=True)
        self.assertEqual(r1["overall_status"], "healthy")
        self.assertEqual(r1["issues_detected"], 0)
        self.assertEqual(r2["overall_status"], "healthy")
        self.assertNotEqual(r1["audit_id"], r2["audit_id"])

        with db_session(self.db_path) as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM integrity_audits;").fetchone()[0]
            self.assertEqual(cnt, 2)

    def test_detects_fk_violations_quiz_mismatch_sync_anomalies_and_bad_timestamps(self):
        # 1. Valid quiz attempt then corrupt score & create incomplete attempt
        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_1", "quiz_id": 1, "answers": {"1": "A", "2": "B"}},
        )
        raw = sqlite3.connect(self.db_path)
        try:
            raw.execute("PRAGMA foreign_keys = OFF;")
            with raw:
                # Orphaned progress referencing missing lesson 999
                raw.execute(
                    "INSERT INTO learning_progress (student_id, lesson_id, status, last_accessed_at, sync_event_id) "
                    "VALUES ('stu_1', 999, 'completed', 'not-a-timestamp', 'bad_fk_prog');"
                )
                # Tampered score on attempt 1 (responses sum to 2, stored score=0)
                raw.execute("UPDATE quiz_attempts SET score = 0 WHERE id = 1;")
                # Stuck processing event + missing payload_hash + bad client_timestamp
                raw.execute(
                    "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status, lifecycle_state, processing_attempts) "
                    "VALUES ('stuck_e', 'stu_1', 'activity', 'activity', '1', '{}', 'bad-ts', 'pending', 'processing', 1);"
                )
                raw.execute(
                    "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status, lifecycle_state, processing_attempts) "
                    "VALUES ('nohash_e', 'stu_1', 'activity', 'activity', '1', '{}', '2026-12-27T04:00:00Z', 'synced', 'processed', 1);"
                )
        finally:
            raw.close()

        report = run_integrity_audit(self.db_path, persist=True)
        self.assertEqual(report["overall_status"], "critical")
        categories = report["issues_by_category"]
        self.assertIn("database_integrity", categories)
        self.assertIn("student_data_integrity", categories)
        self.assertIn("quiz_consistency", categories)
        self.assertIn("synchronization_consistency", categories)
        self.assertIn("timestamp_consistency", categories)

    def test_cli_integrity_audit_json(self):
        runner = self.app.test_cli_runner()
        res = runner.invoke(args=["integrity-audit", "--json"])
        self.assertEqual(res.exit_code, 0)
        parsed = json.loads(res.output)
        self.assertEqual(parsed["overall_status"], "healthy")


if __name__ == "__main__":
    unittest.main()
