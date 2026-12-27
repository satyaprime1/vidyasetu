"""Tests for the Safe Data Recovery Engine, Dry-Run, Rollback, and Audit Trail."""

import json
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from app import create_app
from database import db_session, db_transaction
from services.data_integrity import run_integrity_audit
from services.data_recovery import execute_safe_recovery
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestDataRecoveryEngine(unittest.TestCase):
    """Verify dry-run default, deterministic repairs, snapshot, rollback, and data preservation."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_recovery.db")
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

        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_rec", "quiz_id": 1, "answers": {"1": "A", "2": "B"}},
        )
        self.client.post(
            "/api/progress",
            json={"student_id": "stu_rec", "lesson_id": 1, "status": "completed"},
        )

        raw = sqlite3.connect(self.db_path)
        try:
            raw.execute("PRAGMA foreign_keys = OFF;")
            with raw:
                # 1. Ambiguous orphan progress (must NOT be auto-deleted)
                raw.execute(
                    "INSERT INTO learning_progress (student_id, lesson_id, status, sync_event_id) "
                    "VALUES ('stu_rec', 999, 'in_progress', 'orphan_prog');"
                )
                # 2. Unambiguously repairable score mismatch (stored 0 vs responses sum 2)
                raw.execute("UPDATE quiz_attempts SET score = 0 WHERE id = 1;")
                # 3. Stuck processing event + processed event missing payload_hash & processed_at
                raw.execute(
                    "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status, lifecycle_state, processing_attempts) "
                    "VALUES ('rec_stuck', 'stu_rec', 'activity', 'activity', '1', '{}', '2026-12-27T04:00:00Z', 'pending', 'processing', 1);"
                )
                raw.execute(
                    "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status, lifecycle_state, processing_attempts) "
                    "VALUES ('rec_nohash', 'stu_rec', 'activity', 'activity', '1', '{}', '2026-12-27T04:00:00Z', 'synced', 'processed', 1);"
                )
        finally:
            raw.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_dry_run_previews_without_mutating_and_apply_repairs_safely(self):
        audit = run_integrity_audit(self.db_path, persist=True)

        # Dry-run default
        dry = execute_safe_recovery(self.db_path, audit_id=audit["audit_id"], apply=False)
        self.assertTrue(dry["dry_run"])
        self.assertGreater(dry["repairs_count"], 0)
        self.assertGreater(dry["rejected_count"], 0)

        # Verify DB untouched after dry-run
        with db_session(self.db_path) as conn:
            self.assertEqual(conn.execute("SELECT score FROM quiz_attempts WHERE id = 1;").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM recovery_audit_log;").fetchone()[0], 0)

        # Apply repairs with verified snapshot
        snap = os.path.join(self.temp_dir.name, "pre_repair.db")
        applied = execute_safe_recovery(
            self.db_path, audit_id=audit["audit_id"], apply=True, snapshot_path=snap
        )
        self.assertTrue(os.path.exists(snap))
        self.assertFalse(applied["dry_run"])
        self.assertGreater(applied["repairs_count"], 0)

        with db_session(self.db_path) as conn:
            # Score recalculated to 2
            self.assertEqual(conn.execute("SELECT score FROM quiz_attempts WHERE id = 1;").fetchone()[0], 2)
            # Stuck event transitioned to retryable
            self.assertEqual(
                conn.execute("SELECT lifecycle_state FROM activity_events WHERE event_id = 'rec_stuck';").fetchone()[0],
                "retryable",
            )
            # Missing payload_hash & processed_at backfilled
            nh = conn.execute(
                "SELECT payload_hash, processed_at FROM activity_events WHERE event_id = 'rec_nohash';"
            ).fetchone()
            self.assertIsNotNone(nh["payload_hash"])
            self.assertIsNotNone(nh["processed_at"])
            # Ambiguous orphan progress was NOT deleted
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM learning_progress WHERE sync_event_id = 'orphan_prog';").fetchone()[0],
                1,
            )
            # Valid completed progress preserved
            self.assertEqual(
                conn.execute("SELECT status FROM learning_progress WHERE lesson_id = 1;").fetchone()[0],
                "completed",
            )
            # Audit trail recorded
            self.assertGreater(conn.execute("SELECT COUNT(*) FROM recovery_audit_log;").fetchone()[0], 0)

    def test_recovery_transaction_rollback_on_failure(self):
        audit = run_integrity_audit(self.db_path, persist=True)
        with patch("services.data_recovery.json.dumps", side_effect=RuntimeError("Simulated failure")):
            with self.assertRaises(RuntimeError):
                execute_safe_recovery(self.db_path, audit_id=audit["audit_id"], apply=True)

        with db_session(self.db_path) as conn:
            self.assertEqual(conn.execute("SELECT score FROM quiz_attempts WHERE id = 1;").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM recovery_audit_log;").fetchone()[0], 0)

    def test_cli_integrity_recovery_dry_run_and_apply(self):
        runner = self.app.test_cli_runner()
        dry_res = runner.invoke(args=["integrity-recovery", "--dry-run"])
        self.assertEqual(dry_res.exit_code, 0)
        self.assertTrue(json.loads(dry_res.output)["dry_run"])

        apply_res = runner.invoke(args=["integrity-recovery", "--apply"])
        self.assertEqual(apply_res.exit_code, 0)
        self.assertFalse(json.loads(apply_res.output)["dry_run"])


if __name__ == "__main__":
    unittest.main()
