import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from app import create_app
from config import Config
from database import db_session, db_transaction
from services.auth_service import create_enrollment_token
from services.rate_limiter import reset_rate_limiter


class TestAuthRegistration(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "auth_reg.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_valid_enrollment_and_password_hashing(self):
        tok = create_enrollment_token(self.db_path, student_id="stu-101", role="student")
        res = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": tok["enrollment_token"],
                "username": "  Charan_101 ",
                "password": "StrongPassword!123",
                "student_id": "stu-999",
                "role": "admin",
            },
        )
        self.assertEqual(res.status_code, 201, res.get_json())
        body = res.get_json()
        self.assertEqual(body["account"]["student_id"], "stu-101")
        self.assertEqual(body["account"]["username"], "charan_101")
        self.assertEqual(body["account"]["role"], "student")
        self.assertNotIn("password_hash", body["account"])

        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT password_hash, role FROM auth_accounts WHERE student_id = 'stu-101'"
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertNotEqual(row["password_hash"], "StrongPassword!123")
            self.assertTrue(row["password_hash"].startswith("pbkdf2:sha256:"))
            self.assertEqual(row["role"], "student")

    def test_invalid_expired_and_reused_enrollment_tokens(self):
        bad = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": "not-a-valid-token",
                "username": "stu_bad",
                "password": "StrongPassword!123",
            },
        )
        self.assertEqual(bad.status_code, 400)

        tok = create_enrollment_token(self.db_path, student_id="stu-exp")
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        with db_transaction(self.db_path) as conn:
            conn.execute(
                "UPDATE auth_enrollment_tokens SET expires_at = ? WHERE student_id = 'stu-exp'",
                (past,),
            )
        exp_res = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": tok["enrollment_token"],
                "username": "stu_exp",
                "password": "StrongPassword!123",
            },
        )
        self.assertEqual(exp_res.status_code, 400)

        tok2 = create_enrollment_token(self.db_path, student_id="stu-once")
        ok = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": tok2["enrollment_token"],
                "username": "stu_once",
                "password": "StrongPassword!123",
            },
        )
        self.assertEqual(ok.status_code, 201)

        reused = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": tok2["enrollment_token"],
                "username": "stu_once_2",
                "password": "StrongPassword!123",
            },
        )
        self.assertEqual(reused.status_code, 400)

    def test_duplicate_username_rejected(self):
        t1 = create_enrollment_token(self.db_path, student_id="stu-a")
        t2 = create_enrollment_token(self.db_path, student_id="stu-b")
        r1 = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": t1["enrollment_token"],
                "username": "same_name",
                "password": "StrongPassword!123",
            },
        )
        self.assertEqual(r1.status_code, 201)

        r2 = self.client.post(
            "/api/auth/enroll",
            json={
                "enrollment_token": t2["enrollment_token"],
                "username": "SAME_NAME",
                "password": "StrongPassword!123",
            },
        )
        self.assertEqual(r2.status_code, 409)

    def test_cli_enrollment_creation(self):
        runner = self.app.test_cli_runner()
        res = runner.invoke(args=["auth-create-enrollment", "--student-id", "stu-cli-1"])
        self.assertEqual(res.exit_code, 0, res.output)
        self.assertIn("enrollment_token", res.output)


if __name__ == "__main__":
    unittest.main()
