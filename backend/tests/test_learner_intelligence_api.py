"""API integration tests for Round 7 Timeline and Reporting endpoints."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from tests.auth_test_helper import provision_and_login


class TestLearnerIntelligenceAPI(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "intel_api.db")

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
                VALUES (1, 'MATH-01', 'Mathematics', 'Class 8', 'Fractions', 'Body')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_attempts (
                    student_id, lesson_id, score, total_questions, attempted_at, sync_event_id
                )
                VALUES ('stu-1', 1, 3, 4, '2026-12-20T10:00:00Z', 'intel-quiz-1')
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

    def test_auth_and_all_five_intelligence_endpoints(self):
        self.assertEqual(self.client.get("/api/v1/students/stu-1/timeline").status_code, 401)
        self.assertEqual(
            self.client.get("/api/v1/students/stu-1/timeline", headers=self.stu2_headers).status_code,
            403,
        )

        tl = self.client.get("/api/v1/students/stu-1/timeline", headers=self.stu1_headers)
        self.assertEqual(tl.status_code, 200)
        self.assertEqual(tl.get_json()["pagination"]["total_records"], 1)

        summary = self.client.get(
            "/api/v1/students/stu-1/learning-summary",
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.get_json()["quizzes_attempted"], 1)

        rep_json = self.client.get(
            "/api/v1/students/stu-1/activity-report", headers=self.admin_headers
        )
        self.assertEqual(rep_json.status_code, 200)
        self.assertEqual(rep_json.get_json()["report"]["report_type"], "learner_activity_report")

        rep_csv = self.client.get(
            "/api/v1/students/stu-1/activity-report?format=csv", headers=self.stu1_headers
        )
        self.assertEqual(rep_csv.status_code, 200)
        self.assertIn("text/csv", rep_csv.content_type)
        self.assertIn("evidence_id", rep_csv.get_data(as_text=True))

        bad_fmt = self.client.get(
            "/api/v1/students/stu-1/activity-report?format=xml", headers=self.stu1_headers
        )
        self.assertEqual(bad_fmt.status_code, 400)

        topic_hist = self.client.get(
            "/api/v1/students/stu-1/topic-history", headers=self.stu1_headers
        )
        self.assertEqual(topic_hist.status_code, 200)
        self.assertGreaterEqual(topic_hist.get_json()["topic_count"], 1)

        comp = self.client.get(
            "/api/v1/students/stu-1/progress-comparison?start_date=2026-12-18&end_date=2026-12-24",
            headers=self.stu1_headers,
        )
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(comp.get_json()["current_period"]["quizzes_attempted"], 1)


if __name__ == "__main__":
    unittest.main()
