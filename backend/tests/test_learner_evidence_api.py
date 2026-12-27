"""API integration tests for Round 7 Unified Learner Evidence routes."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from tests.auth_test_helper import provision_and_login


class TestLearnerEvidenceAPI(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "evidence_api.db")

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
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'MATH-01', 'Mathematics', 'Class 8', 'Fractions', 'Lesson body')
                """
            )
            conn.execute(
                """
                INSERT INTO learning_progress (
                    student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id
                )
                VALUES ('stu-1', 1, 'in_progress', 60, '2026-12-26T10:00:00Z', 'ev-api-prog-1')
                """
            )
            conn.commit()
        finally:
            conn.close()

        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]
        self.stu2_headers = provision_and_login(self.app, student_id="stu-2", role="student")["headers"]
        self.admin_headers = provision_and_login(self.app, student_id="admin-1", role="admin")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_unauthenticated_and_cross_student_forbidden(self):
        unauth = self.client.get("/api/v1/students/stu-1/evidence")
        self.assertEqual(unauth.status_code, 401)

        forbidden = self.client.get(
            "/api/v1/students/stu-1/evidence", headers=self.stu2_headers
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_student_admin_and_internal_service_access(self):
        res_stu = self.client.get(
            "/api/v1/students/stu-1/evidence", headers=self.stu1_headers
        )
        self.assertEqual(res_stu.status_code, 200)
        body = res_stu.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["pagination"]["total_records"], 1)

        res_admin = self.client.get(
            "/api/v1/students/stu-1/evidence/summary", headers=self.admin_headers
        )
        self.assertEqual(res_admin.status_code, 200)
        self.assertTrue(res_admin.get_json()["summary"]["has_evidence"])

        res_svc = self.client.get(
            "/api/v1/students/stu-1/evidence/topics",
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(res_svc.status_code, 200)
        self.assertEqual(res_svc.get_json()["topic_count"], 1)

    def test_history_types_and_validation_errors(self):
        history = self.client.get(
            "/api/v1/students/stu-1/evidence/history?sort_order=asc",
            headers=self.stu1_headers,
        )
        self.assertEqual(history.status_code, 200)
        self.assertIn("timeline_span", history.get_json())

        types_res = self.client.get(
            "/api/v1/students/stu-1/evidence/types", headers=self.stu1_headers
        )
        self.assertEqual(types_res.status_code, 200)
        self.assertEqual(len(types_res.get_json()["evidence_types"]), 7)

        bad_type = self.client.get(
            "/api/v1/students/stu-1/evidence?evidence_type=invalid",
            headers=self.stu1_headers,
        )
        self.assertEqual(bad_type.status_code, 400)

        bad_limit = self.client.get(
            "/api/v1/students/stu-1/evidence?limit=9999",
            headers=self.stu1_headers,
        )
        self.assertEqual(bad_limit.status_code, 400)


if __name__ == "__main__":
    unittest.main()
