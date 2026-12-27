"""Unit and API integration tests for Round 7 Evidence Quality, Diagnostics, and Assessment Report."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from services.learner_evidence_quality_service import (
    assess_student_evidence_quality,
    get_evidence_service_diagnostics,
)
from tests.auth_test_helper import provision_and_login


class TestLearnerEvidenceQualityAndDiagnostics(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "quality.db")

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
                VALUES (1, 'MATH-01', 'Mathematics', 'Class 8', 'Linear Equations', 'Content')
                """
            )
            conn.execute(
                """
                INSERT INTO learning_progress (
                    student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id
                )
                VALUES ('stu-1', 1, 'completed', 100, '2026-12-20T10:00:00Z', 'q-prog-1')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_attempts (
                    student_id, lesson_id, score, total_questions, attempted_at, sync_event_id
                )
                VALUES ('stu-1', 1, 4, 4, '2026-12-21T10:00:00Z', 'q-quiz-1')
                """
            )
            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id, client_timestamp, sync_status
                )
                VALUES
                    ('q-act-ok', 'stu-1', 'lesson_viewed', 'lesson', '1', '2026-12-22T10:00:00Z', 'pending'),
                    ('q-act-conflict', 'stu-2', 'lesson_viewed', 'lesson', '1', 'not-a-timestamp', 'conflict')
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

    def test_quality_assessment_clean_and_issue_detection(self):
        clean_report = assess_student_evidence_quality(self.db_path, "stu-1")
        self.assertEqual(clean_report["total_records_inspected"], 3)
        self.assertEqual(clean_report["issue_count"], 0)
        self.assertEqual(clean_report["quality_score_percent"], 100.0)
        self.assertEqual(clean_report["sync_readiness"]["pending_events_count"], 1)

        bad_report = assess_student_evidence_quality(self.db_path, "stu-2")
        self.assertEqual(bad_report["total_records_inspected"], 1)
        self.assertGreaterEqual(bad_report["issue_count"], 2)
        self.assertIn("invalid_timestamp", bad_report["issues_by_type"])
        self.assertIn("sync_conflict_unresolved", bad_report["issues_by_type"])

        empty_report = assess_student_evidence_quality(self.db_path, "stu-empty")
        self.assertEqual(empty_report["total_records_inspected"], 0)
        self.assertIsNone(empty_report["quality_score_percent"])

    def test_diagnostics_and_api_endpoints(self):
        diag = get_evidence_service_diagnostics(self.db_path)
        self.assertEqual(diag["status"], "healthy")
        self.assertEqual(diag["missing_tables"], [])
        self.assertEqual(diag["missing_indexes"], [])

        # Student access & ownership enforcement on /evidence/quality
        self.assertEqual(self.client.get("/api/v1/students/stu-1/evidence/quality").status_code, 401)
        self.assertEqual(
            self.client.get("/api/v1/students/stu-1/evidence/quality", headers=self.stu2_headers).status_code,
            403,
        )
        res_q = self.client.get(
            "/api/v1/students/stu-1/evidence/quality", headers=self.stu1_headers
        )
        self.assertEqual(res_q.status_code, 200)
        self.assertEqual(res_q.get_json()["quality"]["quality_score_percent"], 100.0)

        # Student cannot access admin diagnostics, admin & internal service can
        self.assertEqual(
            self.client.get("/api/v1/students/evidence/diagnostics", headers=self.stu1_headers).status_code,
            403,
        )
        res_diag = self.client.get(
            "/api/v1/students/evidence/diagnostics", headers=self.admin_headers
        )
        self.assertEqual(res_diag.status_code, 200)
        self.assertEqual(res_diag.get_json()["diagnostics"]["status"], "healthy")

        res_diag_svc = self.client.get(
            "/api/v1/students/evidence/diagnostics",
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(res_diag_svc.status_code, 200)

        # Assessment report endpoint
        res_assess = self.client.get(
            "/api/v1/students/stu-1/assessment-report", headers=self.stu1_headers
        )
        self.assertEqual(res_assess.status_code, 200)
        self.assertEqual(res_assess.get_json()["report"]["report_type"], "assessment_history_report")


if __name__ == "__main__":
    unittest.main()
