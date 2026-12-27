import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestRound6SyncAndSecurity(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "r6_sync_sec.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-r6-a", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-r6-b", role="student")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Light', 'Body')"
            )

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_security_headers_applied_across_responses(self):
        pub = self.client.get("/api/lessons")
        self.assertEqual(pub.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(pub.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(pub.headers.get("Referrer-Policy"), "no-referrer")
        self.assertIn("X-Request-ID", pub.headers)

        auth_res = self.client.get("/api/auth/me", headers=self.stu_a["headers"])
        self.assertEqual(auth_res.headers.get("Cache-Control"), "no-store")

    def test_sync_conflict_listing_ownership_and_manual_resolution(self):
        # First record newer progress on server
        newer = {
            "event_id": "evt-r6-newer-1",
            "entity_type": "learning_progress",
            "entity_id": "1",
            "event_type": "progress_update",
            "client_timestamp": "2026-02-10T12:00:00Z",
            "payload": {"lesson_id": 1, "status": "completed", "completion_percent": 100},
        }
        s1 = self.client.post("/api/sync", json={"events": [newer]}, headers=self.stu_a["headers"])
        self.assertEqual(s1.status_code, 200)

        # Older offline event for same lesson -> persisted with sync_status='conflict'
        stale = {
            "event_id": "evt-r6-conf-1",
            "entity_type": "learning_progress",
            "entity_id": "1",
            "event_type": "progress_update",
            "client_timestamp": "2026-02-10T08:00:00Z",
            "payload": {"lesson_id": 1, "status": "in_progress", "completion_percent": 40},
        }
        s2 = self.client.post("/api/sync", json={"events": [stale]}, headers=self.stu_a["headers"])
        self.assertEqual(s2.status_code, 200)
        self.assertEqual(len(s2.get_json()["conflicts"]), 1)

        # Student A sees 1 unresolved conflict; Student B cannot resolve it
        listed = self.client.get("/api/sync/conflicts", headers=self.stu_a["headers"])
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.get_json()["total_conflicts"], 1)

        forbid = self.client.post(
            "/api/sync/conflicts/evt-r6-conf-1/resolve",
            json={"resolution": "keep_server"},
            headers=self.stu_b["headers"],
        )
        self.assertEqual(forbid.status_code, 403)

        resolved = self.client.post(
            "/api/sync/conflicts/evt-r6-conf-1/resolve",
            json={"resolution": "keep_server"},
            headers=self.stu_a["headers"],
        )
        self.assertEqual(resolved.status_code, 200)
        self.assertEqual(resolved.get_json()["event"]["sync_status"], "synced")

        listed_after = self.client.get("/api/sync/conflicts", headers=self.stu_a["headers"])
        self.assertEqual(listed_after.get_json()["total_conflicts"], 0)


if __name__ == "__main__":
    unittest.main()
