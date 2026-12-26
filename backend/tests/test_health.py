"""Tests for the VidyaSetu Flask application and /api/health endpoint."""

import os
import tempfile
import unittest
from app import create_app


class TestHealthEndpoint(unittest.TestCase):
    """Verify Flask app startup and GET /api/health behavior."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_health.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_health_returns_200_and_expected_payload(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {
                "status": "success",
                "message": "VidyaSetu backend is running",
            },
        )

    def test_unknown_route_returns_json_404(self):
        response = self.client.get("/api/nonexistent")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["status"], "error")


if __name__ == "__main__":
    unittest.main()
