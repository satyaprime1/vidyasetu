import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from app import create_app
from config import Config
from database import db_session, db_transaction
from services.auth_service import create_enrollment_token, enroll_with_token
from services.rate_limiter import reset_rate_limiter
from services.token_service import hash_token


class TestAuthTokens(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "auth_tokens.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        tok = create_enrollment_token(self.db_path, student_id="stu-tok")
        enroll_with_token(
            self.db_path,
            tok["enrollment_token"],
            username="student_tok",
            password="StrongPassword!123",
        )
        login_res = self.client.post(
            "/api/auth/login",
            json={"username": "student_tok", "password": "StrongPassword!123"},
        )
        self.login_body = login_res.get_json()

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_tokens_are_stored_only_as_sha256_hashes(self):
        access = self.login_body["access_token"]
        refresh = self.login_body["refresh_token"]
        with db_session(self.db_path) as conn:
            hashes = {
                r["token_hash"]
                for r in conn.execute("SELECT token_hash FROM auth_sessions").fetchall()
            }
            self.assertNotIn(access, hashes)
            self.assertNotIn(refresh, hashes)
            self.assertIn(hash_token(access), hashes)
            self.assertIn(hash_token(refresh), hashes)

    def test_access_token_expiration_and_invalid_token_rejected(self):
        bad = self.client.get(
            "/api/auth/me", headers={"Authorization": "Bearer bogus-token"}
        )
        self.assertEqual(bad.status_code, 401)

        access_hash = hash_token(self.login_body["access_token"])
        past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        with db_transaction(self.db_path) as conn:
            conn.execute(
                "UPDATE auth_sessions SET expires_at = ? WHERE token_hash = ?",
                (past, access_hash),
            )

        expired = self.client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {self.login_body['access_token']}"},
        )
        self.assertEqual(expired.status_code, 401)

    def test_refresh_rotation_and_replay_detection_revokes_family(self):
        old_refresh = self.login_body["refresh_token"]
        ref_res = self.client.post(
            "/api/auth/refresh", json={"refresh_token": old_refresh}
        )
        self.assertEqual(ref_res.status_code, 200)
        new_access = ref_res.get_json()["access_token"]
        new_refresh = ref_res.get_json()["refresh_token"]
        self.assertNotEqual(old_refresh, new_refresh)

        # Replay of old refresh token revokes the entire family (including new_access & new_refresh)
        replay = self.client.post(
            "/api/auth/refresh", json={"refresh_token": old_refresh}
        )
        self.assertEqual(replay.status_code, 401)
        self.assertEqual(replay.get_json()["details"]["code"], "token_replay")

        after_replay_me = self.client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {new_access}"}
        )
        self.assertEqual(after_replay_me.status_code, 401)

        after_replay_ref = self.client.post(
            "/api/auth/refresh", json={"refresh_token": new_refresh}
        )
        self.assertEqual(after_replay_ref.status_code, 401)

    def test_logout_revokes_session(self):
        access = self.login_body["access_token"]
        out = self.client.post(
            "/api/auth/logout", headers={"Authorization": f"Bearer {access}"}
        )
        self.assertEqual(out.status_code, 200)
        me = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {access}"})
        self.assertEqual(me.status_code, 401)


if __name__ == "__main__":
    unittest.main()
