"""Round 4 tests for API error reliability, request ID consistency, and security."""

import os
import tempfile
import unittest
from app import create_app
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestRound4APIReliability(unittest.TestCase):
    """Verify request_id in JSON error responses, malformed inputs, and regression compatibility."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r4_api.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "MAX_CONTENT_LENGTH": 512,
                "RATE_LIMIT_ENABLED": False,
            }
        )
        self.client = make_authenticated_client(self.app)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_error_responses_include_matching_request_id(self):
        # Malformed JSON
        r_json = self.client.post(
            "/api/sync",
            data="{not-json",
            content_type="application/json",
            headers={"X-Request-ID": "req-err-1"},
        )
        self.assertEqual(r_json.status_code, 400)
        self.assertEqual(r_json.headers["X-Request-ID"], "req-err-1")
        self.assertEqual(r_json.get_json()["request_id"], "req-err-1")

        # 404 handler includes request_id
        r_404 = self.client.get("/api/does-not-exist")
        self.assertEqual(r_404.status_code, 404)
        self.assertEqual(r_404.get_json()["request_id"], r_404.headers["X-Request-ID"])

        # Oversized request -> 413 includes request_id
        r_413 = self.client.post(
            "/api/sync",
            json={"student_id": "s", "events": [{"x": "a" * 1024}]},
        )
        self.assertEqual(r_413.status_code, 413)
        self.assertEqual(r_413.get_json()["request_id"], r_413.headers["X-Request-ID"])

    def test_database_error_masks_sensitive_details(self):
        os.remove(self.db_path)
        r_500 = self.client.get("/api/lessons")
        self.assertEqual(r_500.status_code, 500)
        body = r_500.get_json()
        self.assertIn("request_id", body)
        self.assertNotIn("Traceback", body["message"])
        self.assertNotIn("test_r4_api.db", body["message"])


if __name__ == "__main__":
    unittest.main()
