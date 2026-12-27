import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_session
from services.auth_service import create_enrollment_token, enroll_with_token, set_account_active
from services.rate_limiter import reset_rate_limiter


class TestAuthLogin(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "auth_login.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            AUTH_LOGIN_RATE_LIMIT_PER_MINUTE = 4
            AUTH_MAX_FAILED_LOGINS = 3

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        tok = create_enrollment_token(self.db_path, student_id="stu-login")
        enroll_with_token(
            self.db_path,
            tok["enrollment_token"],
            username="student_login",
            password="CorrectPassword!123",
        )

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_login_success_and_generic_error_on_invalid_credentials(self):
        bad_user = self.client.post(
            "/api/auth/login",
            json={"username": "no_such_user", "password": "CorrectPassword!123"},
        )
        self.assertEqual(bad_user.status_code, 401)

        bad_pass = self.client.post(
            "/api/auth/login",
            json={"username": "student_login", "password": "WrongPassword!"},
        )
        self.assertEqual(bad_pass.status_code, 401)
        self.assertEqual(bad_user.get_json()["message"], bad_pass.get_json()["message"])

        ok = self.client.post(
            "/api/auth/login",
            json={"username": "STUDENT_LOGIN", "password": "CorrectPassword!123"},
        )
        self.assertEqual(ok.status_code, 200)
        body = ok.get_json()
        self.assertTrue(body["success"])
        self.assertEqual(body["token_type"], "Bearer")
        self.assertEqual(body["role"], "student")
        self.assertEqual(body["student"]["student_id"], "stu-login")

        me = self.client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {body['access_token']}"},
        )
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.get_json()["student_id"], "stu-login")

    def test_account_deactivation_blocks_login_and_existing_tokens(self):
        ok = self.client.post(
            "/api/auth/login",
            json={"username": "student_login", "password": "CorrectPassword!123"},
        )
        token = ok.get_json()["access_token"]

        set_account_active(self.db_path, student_id="stu-login", is_active=False)

        me = self.client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(me.status_code, 401)

        relogin = self.client.post(
            "/api/auth/login",
            json={"username": "student_login", "password": "CorrectPassword!123"},
        )
        self.assertEqual(relogin.status_code, 401)

    def test_login_rate_limiting_and_audit_logging(self):
        for _ in range(4):
            self.client.post(
                "/api/auth/login",
                json={"username": "student_login", "password": "WrongPassword!"},
            )
        throttled = self.client.post(
            "/api/auth/login",
            json={"username": "student_login", "password": "WrongPassword!"},
        )
        self.assertEqual(throttled.status_code, 429)

        with db_session(self.db_path) as conn:
            events = conn.execute(
                "SELECT event_type, success FROM auth_audit_events ORDER BY id"
            ).fetchall()
            self.assertTrue(any(r["event_type"] == "login_failure" for r in events))


if __name__ == "__main__":
    unittest.main()
