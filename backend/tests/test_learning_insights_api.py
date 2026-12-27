import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.learning_insights_service import invalidate_insights_cache
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestLearningInsightsAPI(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        invalidate_insights_cache()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "insights_api.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-ins-a", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-ins-b", role="student")
        self.admin = provision_and_login(self.app, student_id="adm-ins-1", role="admin")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Light', 'Optics')"
            )

    def tearDown(self):
        invalidate_insights_cache()
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_student_insights_endpoints_ownership_and_admin_overview(self):
        self.assertEqual(
            self.client.get("/api/insights/student/stu-ins-a").status_code, 401
        )
        self.assertEqual(
            self.client.get(
                "/api/insights/student/stu-ins-a", headers=self.stu_b["headers"]
            ).status_code,
            403,
        )

        for path in (
            "/api/insights/student/stu-ins-a",
            "/api/insights/student/stu-ins-a/trends",
            "/api/insights/student/stu-ins-a/risk",
            "/api/insights/student/stu-ins-a/topics",
        ):
            res = self.client.get(path, headers=self.stu_a["headers"])
            self.assertEqual(res.status_code, 200, path)

        # Student cannot access cohort overview
        self.assertEqual(
            self.client.get(
                "/api/insights/overview", headers=self.stu_a["headers"]
            ).status_code,
            403,
        )
        adm_res = self.client.get(
            "/api/insights/overview", headers=self.admin["headers"]
        )
        self.assertEqual(adm_res.status_code, 200)
        self.assertGreaterEqual(adm_res.get_json()["total_students"], 2)

        # Invalid query parameters rejected
        self.assertEqual(
            self.client.get(
                "/api/insights/student/stu-ins-a/trends?days=0",
                headers=self.stu_a["headers"],
            ).status_code,
            400,
        )


if __name__ == "__main__":
    unittest.main()
