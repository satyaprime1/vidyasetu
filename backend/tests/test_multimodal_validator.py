"""Unit and API tests for Multimodal Package Completeness Validator and Query Plans."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from tests.auth_test_helper import provision_and_login


class TestMultimodalValidatorAndIndexes(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "validator.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "test-internal-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) VALUES (1, 'L1', 'Science', 'Class 8', 'Title', 'Body');"
            )
            conn.commit()
        finally:
            conn.close()

        self.admin_headers = provision_and_login(self.app, student_id="admin-1", role="admin")["headers"]
        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_completeness_validator_and_indexes(self):
        # Verify new composite indexes exist and are used without temp B-tree
        conn = get_db_connection(self.db_path)
        try:
            plan_pkg = " ".join(
                r["detail"]
                for r in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT * FROM multimodal_packages WHERE availability_status = 'published' ORDER BY id DESC LIMIT 20 OFFSET 0;"
                ).fetchall()
            )
            self.assertIn("idx_multimodal_packages_avail_id", plan_pkg)
            plan_act = " ".join(
                r["detail"]
                for r in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT * FROM multimodal_activities WHERE student_id = 'stu-1' ORDER BY client_timestamp DESC, id DESC LIMIT 20 OFFSET 0;"
                ).fetchall()
            )
            self.assertIn("idx_multimodal_activities_student_ts", plan_act)
        finally:
            conn.close()

        # Create incomplete package
        pkg = self.client.post(
            "/api/v1/multimodal/packages",
            json={"package_code": "VAL-PKG-1", "lesson_id": 1, "simplified_notes": "Notes"},
            headers=self.admin_headers,
        ).get_json()["package"]
        pid = pkg["id"]

        # Student blocked from admin validator & incomplete list (403)
        self.assertEqual(
            self.client.post(f"/api/v1/multimodal/packages/{pid}/validate", headers=self.stu1_headers).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/v1/multimodal/packages/incomplete", headers=self.stu1_headers).status_code,
            403,
        )

        # Validate & persist 'incomplete' status
        val = self.client.post(
            f"/api/v1/multimodal/packages/{pid}/validate",
            json={"persist_status": True},
            headers=self.admin_headers,
        )
        self.assertEqual(val.status_code, 200)
        v_body = val.get_json()["validation"]
        self.assertFalse(v_body["is_ready_for_publication"])
        self.assertEqual(v_body["recommended_validation_status"], "incomplete")
        self.assertIn("content_te", v_body["missing_components"])
        self.assertIn("audio_asset", v_body["missing_components"])

        inc = self.client.get("/api/v1/multimodal/packages/incomplete", headers=self.admin_headers)
        self.assertEqual(inc.status_code, 200)
        self.assertEqual(inc.get_json()["pagination"]["total_records"], 1)


if __name__ == "__main__":
    unittest.main()
