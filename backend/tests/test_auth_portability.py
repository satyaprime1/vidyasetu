import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestAuthPortability(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_a = os.path.join(self.tmpdir.name, "src.db")
        self.db_b = os.path.join(self.tmpdir.name, "dst.db")

        class CfgA(Config):
            DATABASE_PATH = self.db_a
            TESTING = True

        class CfgB(Config):
            DATABASE_PATH = self.db_b
            TESTING = True

        self.app_a = create_app(CfgA)
        self.app_b = create_app(CfgB)
        self.client_a = self.app_a.test_client()
        self.client_b = self.app_b.test_client()

        for db in (self.db_a, self.db_b):
            with db_transaction(db) as conn:
                conn.execute(
                    """
                    INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                    VALUES (1, 'SCI-8-01', 'Science', 'Class 8', 'Light', 'Optics')
                    """
                )

        self.stu_a = provision_and_login(self.app_a, student_id="stu-port", role="student")
        self.stu_b_same = provision_and_login(self.app_b, student_id="stu-port", role="student")
        self.stu_b_other = provision_and_login(self.app_b, student_id="stu-other", role="student")

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_authenticated_export_preview_and_import_with_cross_student_block(self):
        self.assertEqual(self.client_a.get("/api/students/me/export").status_code, 401)

        self.client_a.post(
            "/api/progress",
            json={"lesson_id": 1, "status": "completed"},
            headers=self.stu_a["headers"],
        )

        exp = self.client_a.get("/api/students/me/export", headers=self.stu_a["headers"])
        self.assertEqual(exp.status_code, 200)
        package = exp.get_json()["package"]
        self.assertEqual(package["student_id"], "stu-port")

        # Another student cannot import stu-port's package into their own account
        cross_prev = self.client_b.post(
            "/api/students/me/import/preview",
            json={"package": package},
            headers=self.stu_b_other["headers"],
        )
        self.assertEqual(cross_prev.status_code, 403)

        # Authenticated stu-port previews and imports into installation B
        prev = self.client_b.post(
            "/api/students/me/import/preview",
            json={"package": package},
            headers=self.stu_b_same["headers"],
        )
        self.assertEqual(prev.status_code, 200)
        self.assertTrue(prev.get_json()["preview"]["valid"])

        imp = self.client_b.post(
            "/api/students/me/import",
            json={"package": package},
            headers=self.stu_b_same["headers"],
        )
        self.assertEqual(imp.status_code, 200)
        self.assertEqual(imp.get_json()["result"]["counts"]["imported"], 1)

        # Duplicate import rejected with 409
        dup = self.client_b.post(
            "/api/students/me/import",
            json={"package": package},
            headers=self.stu_b_same["headers"],
        )
        self.assertEqual(dup.status_code, 409)


if __name__ == "__main__":
    unittest.main()
