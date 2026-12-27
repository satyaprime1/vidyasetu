import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestAuthorizationRBAC(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "authz.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "svc-secret-key-xyz"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.student = provision_and_login(self.app, student_id="stu-1", role="student")
        self.admin = provision_and_login(self.app, student_id="adm-1", role="admin")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'SCI-8-01', 'Science', 'Class 8', 'Cells', 'Body')
                """
            )

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_public_catalog_and_basic_health_remain_accessible(self):
        self.assertEqual(self.client.get("/api/lessons").status_code, 200)
        self.assertEqual(self.client.get("/api/lessons/1").status_code, 200)
        self.assertEqual(self.client.get("/api/health").status_code, 200)

    def test_health_details_restricted_to_admin(self):
        self.assertEqual(self.client.get("/api/health?details=true").status_code, 401)
        self.assertEqual(
            self.client.get(
                "/api/health?details=true", headers=self.student["headers"]
            ).status_code,
            403,
        )
        ok = self.client.get("/api/health?details=true", headers=self.admin["headers"])
        self.assertEqual(ok.status_code, 200)
        self.assertIn("checks", ok.get_json())

    def test_quiz_generate_requires_admin_or_internal_service_key(self):
        payload = {
            "lesson_id": 1,
            "title": "Cells Quiz",
            "questions": [
                {
                    "question_text": "Basic unit of life?",
                    "options": ["Cell", "Atom"],
                    "correct_option": "Cell",
                }
            ],
        }
        self.assertEqual(self.client.post("/api/quiz/generate", json=payload).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/quiz/generate", json=payload, headers=self.student["headers"]
            ).status_code,
            403,
        )
        svc = self.client.post(
            "/api/quiz/generate",
            json=payload,
            headers={"X-Internal-Service-Key": "svc-secret-key-xyz"},
        )
        self.assertEqual(svc.status_code, 201)

    def test_production_forbids_legacy_dev_mode(self):
        class BadProdCfg(Config):
            DATABASE_PATH = self.db_path
            APP_ENV = "production"
            AUTH_ALLOW_LEGACY_DEV_MODE = True

        with self.assertRaises(RuntimeError):
            create_app(BadProdCfg)


if __name__ == "__main__":
    unittest.main()
