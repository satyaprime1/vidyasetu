import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestRound6SyncBatches(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "r6_batches.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-batch-a", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-batch-b", role="student")
        self.admin = provision_and_login(self.app, student_id="adm-batch", role="admin")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Force', 'Body')"
            )

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_sync_batch_persistence_idempotent_replay_and_ownership(self):
        payload = {
            "client_batch_id": "cli-batch-001",
            "events": [
                {
                    "event_id": "evt-b-1",
                    "entity_type": "activity",
                    "entity_id": "1",
                    "event_type": "lesson_viewed",
                    "client_timestamp": "2026-02-10T10:00:00Z",
                    "payload": {"lesson_id": 1},
                }
            ],
        }
        r1 = self.client.post("/api/sync", json=payload, headers=self.stu_a["headers"])
        self.assertEqual(r1.status_code, 200)
        b1 = r1.get_json()
        self.assertFalse(b1["idempotent_replay"])
        batch_id = b1["batch_id"]
        self.assertTrue(batch_id.startswith("batch_"))

        # Repeating exact client_batch_id replays the persisted batch without re-applying
        r2 = self.client.post("/api/sync", json=payload, headers=self.stu_a["headers"])
        self.assertEqual(r2.status_code, 200)
        b2 = r2.get_json()
        self.assertTrue(b2["idempotent_replay"])
        self.assertEqual(b2["batch_id"], batch_id)

        # Student A lists and fetches batch; Student B is forbidden
        listed = self.client.get("/api/sync/batches?status=success", headers=self.stu_a["headers"])
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.get_json()["total_batches"], 1)

        detail_ok = self.client.get(
            f"/api/sync/batches/{batch_id}", headers=self.stu_a["headers"]
        )
        self.assertEqual(detail_ok.status_code, 200)
        self.assertEqual(detail_ok.get_json()["batch"]["applied_count"], 1)

        detail_forbid = self.client.get(
            f"/api/sync/batches/{batch_id}", headers=self.stu_b["headers"]
        )
        self.assertEqual(detail_forbid.status_code, 403)

    def test_sync_diagnostics_restricted_to_admin(self):
        self.assertEqual(self.client.get("/api/sync/diagnostics").status_code, 401)
        self.assertEqual(
            self.client.get("/api/sync/diagnostics", headers=self.stu_a["headers"]).status_code,
            403,
        )
        adm = self.client.get("/api/sync/diagnostics", headers=self.admin["headers"])
        self.assertEqual(adm.status_code, 200)
        diag = adm.get_json()["diagnostics"]
        self.assertIn("batches", diag)
        self.assertIn("events", diag)

    def test_batch_recording_failure_is_reported_after_event_processing(self):
        payload = {
            "client_batch_id": "cli-batch-db-failure",
            "events": [
                {
                    "event_id": "evt-batch-db-failure",
                    "entity_type": "activity",
                    "entity_id": "1",
                    "event_type": "lesson_viewed",
                    "client_timestamp": "2026-02-10T10:00:00Z",
                    "payload": {"lesson_id": 1},
                }
            ],
        }
        with patch(
            "routes.sync.record_sync_batch",
            side_effect=sqlite3.OperationalError("database unavailable"),
        ):
            response = self.client.post(
                "/api/sync", json=payload, headers=self.stu_a["headers"]
            )

        self.assertEqual(response.status_code, 500)
        self.assertIn(
            "batch history could not be recorded",
            response.get_json()["message"],
        )


if __name__ == "__main__":
    unittest.main()
