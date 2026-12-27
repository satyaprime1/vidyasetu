import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestRound6AIContextAndHealth(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "r6_ai_health.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "r6-ai-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-r6-ai", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-r6-other", role="student")
        self.admin = provision_and_login(self.app, student_id="adm-r6", role="admin")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Light', 'Body')"
            )

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_health_readiness_separation_and_admin_details(self):
        r_pub = self.client.get("/api/health/ready")
        self.assertEqual(r_pub.status_code, 200)
        body = r_pub.get_json()
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["app"], "ok")
        self.assertEqual(body["database"], "ok")
        self.assertNotIn("dependencies", body)

        self.assertEqual(self.client.get("/api/health/ready?details=true").status_code, 401)
        self.assertEqual(
            self.client.get("/api/health/ready?details=true", headers=self.stu_a["headers"]).status_code,
            403,
        )
        r_adm = self.client.get("/api/health/ready?details=true", headers=self.admin["headers"])
        self.assertEqual(r_adm.status_code, 200)
        self.assertIn("dependencies", r_adm.get_json())

    def test_ai_context_endpoint_ownership_and_service_key(self):
        self.assertEqual(
            self.client.get("/api/assistant/context/stu-r6-ai").status_code, 401
        )
        self.assertEqual(
            self.client.get(
                "/api/assistant/context/stu-r6-ai", headers=self.stu_b["headers"]
            ).status_code,
            403,
        )

        stu_ok = self.client.get(
            "/api/assistant/context/stu-r6-ai?lesson_id=1",
            headers=self.stu_a["headers"],
        )
        self.assertEqual(stu_ok.status_code, 200)
        ctx = stu_ok.get_json()["context"]
        self.assertEqual(ctx["student_id"], "stu-r6-ai")
        self.assertEqual(ctx["lesson_context"]["id"], 1)
        self.assertIn("learning_risk", ctx)
        self.assertIn("recommendations", ctx)

        svc_ok = self.client.get(
            "/api/assistant/context/stu-r6-ai?lesson_id=1",
            headers={"X-Internal-Service-Key": "r6-ai-service-key"},
        )
        self.assertEqual(svc_ok.status_code, 200)


if __name__ == "__main__":
    unittest.main()
