import os
import sqlite3
import tempfile
import time
import unittest

from app import create_app
from config import Config
from database import db_session, db_transaction, init_db
from services.rate_limiter import reset_rate_limiter
from services.sync_reliability import upsert_retryable_event
from tests.auth_test_helper import provision_and_login


class TestRound6MigrationAndPerf(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "r6_mig.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-r6-mig", role="student")
        self.other = provision_and_login(self.app, student_id="stu-r6-other2", role="student")

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_legacy_database_migration_preserves_existing_records(self):
        legacy_db = os.path.join(self.tmpdir.name, "legacy.db")
        conn = sqlite3.connect(legacy_db)
        try:
            conn.executescript(
                """
                CREATE TABLE lessons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lesson_code TEXT NOT NULL UNIQUE,
                    subject TEXT NOT NULL,
                    grade TEXT NOT NULL DEFAULT 'Class 8',
                    title TEXT NOT NULL,
                    content_en TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
                    updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
                );
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'LEG-1', 'Science', 'Class 8', 'Legacy Lesson', 'Preserved');
                CREATE TABLE learning_progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    lesson_id INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'not_started',
                    completion_percent INTEGER NOT NULL DEFAULT 0,
                    last_accessed_at TEXT,
                    sync_event_id TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
                    updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
                );
                INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, sync_event_id)
                VALUES ('stu-legacy', 1, 'completed', 100, 'leg-evt-1');
                """
            )
            conn.commit()
        finally:
            conn.close()

        # Run additive init_db migration twice
        init_db(legacy_db)
        init_db(legacy_db)

        with db_session(legacy_db) as c2:
            lp = c2.execute(
                "SELECT status, completion_percent FROM learning_progress WHERE student_id = 'stu-legacy'"
            ).fetchone()
            self.assertIsNotNone(lp)
            self.assertEqual(lp["status"], "completed")
            self.assertEqual(lp["completion_percent"], 100)

    def test_retryable_sync_events_listing_and_ownership(self):
        with db_transaction(self.db_path) as conn:
            upsert_retryable_event(
                conn,
                event_id="evt-ret-1",
                student_id="stu-r6-mig",
                event_type="lesson_viewed",
                entity_type="activity",
                entity_id="1",
                payload={"lesson_id": 1},
                payload_hash="h1",
                client_timestamp="2026-02-10T10:00:00Z",
                now_iso="2026-02-10T10:00:01Z",
                error_code="TRANSIENT_FAILURE",
                max_retries=3,
            )

        res = self.client.get("/api/sync/retryable", headers=self.stu["headers"])
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["total_retryable"], 1)
        self.assertEqual(body["retryable_events"][0]["event_id"], "evt-ret-1")

        forbid = self.client.get(
            "/api/sync/retryable?student_id=stu-r6-mig",
            headers=self.other["headers"],
        )
        self.assertEqual(forbid.status_code, 403)

    def test_unhandled_exception_returns_sanitized_json_and_latency_bounds(self):
        @self.app.route("/api/_test_boom")
        def _boom():
            raise RuntimeError("sensitive internal trace")

        self.app.config["PROPAGATE_EXCEPTIONS"] = False
        err = self.client.get("/api/_test_boom")
        self.assertEqual(err.status_code, 500)
        body = err.get_json()
        self.assertEqual(body["status"], "error")
        self.assertIn("request_id", body)
        self.assertNotIn("sensitive internal trace", body["message"])

        t0 = time.perf_counter()
        ready = self.client.get("/api/health/ready")
        ready_ms = (time.perf_counter() - t0) * 1000
        self.assertEqual(ready.status_code, 200)
        self.assertLess(ready_ms, 500.0)


if __name__ == "__main__":
    unittest.main()
