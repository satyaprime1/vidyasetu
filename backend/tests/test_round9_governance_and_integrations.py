"""Unit and API tests for Round 9 Integration Health and Data Governance."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from tests.auth_test_helper import provision_and_login


class TestRound9GovernanceAndIntegrations(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "round9.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "test-internal-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id, client_timestamp, sync_status
                )
                VALUES ('old-ev-1', 'stu-1', 'lesson_viewed', 'lesson', '1', '2024-01-01T10:00:00Z', 'synced')
                """
            )
            conn.commit()
        finally:
            conn.close()

        self.admin_headers = provision_and_login(self.app, student_id="admin-1", role="admin")["headers"]
        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]
        self.stu2_headers = provision_and_login(self.app, student_id="stu-2", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_integration_health_and_data_governance_workflows(self):
        # 1. Student blocked from integration & admin governance endpoints (403)
        self.assertEqual(
            self.client.get("/api/v1/integrations/health", headers=self.stu1_headers).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/v1/governance/retention-policy", headers=self.stu1_headers).status_code,
            403,
        )

        # 2. Internal service records success + failure integration events idempotently
        ev1 = self.client.post(
            "/api/v1/integrations/events",
            json={
                "event_id": "int-ev-1",
                "provider_name": "gemini_studio",
                "operation": "generate_notes",
                "status": "success",
                "latency_ms": 120.5,
            },
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(ev1.status_code, 201)

        ev1_replay = self.client.post(
            "/api/v1/integrations/events",
            json={
                "event_id": "int-ev-1",
                "provider_name": "gemini_studio",
                "operation": "generate_notes",
                "status": "success",
            },
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(ev1_replay.status_code, 200)
        self.assertTrue(ev1_replay.get_json()["idempotent_replay"])

        ev2 = self.client.post(
            "/api/v1/integrations/events",
            json={
                "event_id": "int-ev-2",
                "provider_name": "gemini_studio",
                "operation": "generate_audio",
                "status": "timeout",
                "latency_ms": 5000.0,
                "error_category": "timeout",
                "error_message": "Upstream timeout",
            },
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(ev2.status_code, 201)
        ev2_row_id = ev2.get_json()["event"]["id"]

        health = self.client.get("/api/v1/integrations/health", headers=self.admin_headers)
        self.assertEqual(health.status_code, 200)
        h_body = health.get_json()["integration_health"]
        self.assertEqual(h_body["total_events"], 2)
        self.assertEqual(h_body["unresolved_failures"], 1)
        self.assertEqual(h_body["success_rate_percent"], 50.0)

        # Resolve failure
        res_ev = self.client.patch(
            f"/api/v1/integrations/events/{ev2_row_id}/resolve",
            json={"resolution_notes": "Recovered on retry"},
            headers=self.admin_headers,
        )
        self.assertEqual(res_ev.status_code, 200)
        self.assertTrue(res_ev.get_json()["event"]["is_resolved"])

        # 3. Admin updates retention policy & student previews dry-run governance
        put_pol = self.client.put(
            "/api/v1/governance/retention-policy",
            json={"activity_events_retention_days": 180, "preserve_completed_assessments": True},
            headers=self.admin_headers,
        )
        self.assertEqual(put_pol.status_code, 200)
        self.assertEqual(put_pol.get_json()["policy"]["activity_events_retention_days"], 180)

        # Cross-student governance preview forbidden (403)
        self.assertEqual(
            self.client.get("/api/v1/governance/students/stu-1/preview", headers=self.stu2_headers).status_code,
            403,
        )
        prev = self.client.get(
            "/api/v1/governance/students/stu-1/preview?reference_date=2026-12-27",
            headers=self.stu1_headers,
        )
        self.assertEqual(prev.status_code, 200)
        p_body = prev.get_json()["governance_preview"]
        self.assertTrue(p_body["dry_run"])
        self.assertEqual(p_body["eligible_for_archival"]["synced_activity_events"], 1)

        audit = self.client.get("/api/v1/governance/audit-log", headers=self.admin_headers)
        self.assertEqual(audit.status_code, 200)
        self.assertEqual(audit.get_json()["pagination"]["total_records"], 2)


if __name__ == "__main__":
    unittest.main()
