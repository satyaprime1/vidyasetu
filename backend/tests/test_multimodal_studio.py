"""Comprehensive unit and API tests for Round 8 Adaptive Multimodal Learning Studio."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from tests.auth_test_helper import provision_and_login


class TestMultimodalStudio(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "multimodal.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "test-internal-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'SCI-01', 'Science', 'Class 8', 'Force and Pressure', 'Lesson text')
                """
            )
            conn.commit()
        finally:
            conn.close()

        self.admin_headers = provision_and_login(self.app, student_id="admin-1", role="admin")["headers"]
        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]
        self.stu2_headers = provision_and_login(self.app, student_id="stu-2", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_package_assets_manifest_incremental_sync_and_activities(self):
        # 1. Student cannot create packages (403)
        self.assertEqual(
            self.client.post(
                "/api/v1/multimodal/packages",
                json={"package_code": "PKG-SCI-1", "lesson_id": 1},
                headers=self.stu1_headers,
            ).status_code,
            403,
        )

        # 2. Internal service / AI creates a draft multimodal package
        pkg_res = self.client.post(
            "/api/v1/multimodal/packages",
            json={
                "package_code": "PKG-SCI-1",
                "lesson_id": 1,
                "simplified_notes": "Force is a push or pull.",
                "detailed_explanation": "Detailed physics notes.",
                "content_en": "English text",
                "content_te": "బలం అంటే నెట్టడం లేదా లాగడం.",
                "learning_objectives": ["Define force", "Identify pressure"],
                "interactive_activities": [{"id": "act-1", "title": "Push vs Pull"}],
                "source_references": ["NCERT Class 8 Ch 11"],
            },
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(pkg_res.status_code, 201)
        pkg_id = pkg_res.get_json()["package"]["id"]

        # Duplicate (package_code, version) rejected (409)
        self.assertEqual(
            self.client.post(
                "/api/v1/multimodal/packages",
                json={"package_code": "PKG-SCI-1", "lesson_id": 1, "version": 1},
                headers=self.admin_headers,
            ).status_code,
            409,
        )

        # Draft hidden from students (403)
        self.assertEqual(
            self.client.get(f"/api/v1/multimodal/packages/{pkg_id}", headers=self.stu1_headers).status_code,
            403,
        )

        # 3. Attach audio & diagram assets; reject unsafe path and unsupported mime
        self.assertEqual(
            self.client.post(
                f"/api/v1/multimodal/packages/{pkg_id}/assets",
                json={
                    "asset_code": "bad-path",
                    "asset_type": "audio_explanation",
                    "mime_type": "audio/mpeg",
                    "file_size_bytes": 1024,
                    "asset_url": "../../etc/passwd",
                },
                headers=self.admin_headers,
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/multimodal/packages/{pkg_id}/assets",
                json={
                    "asset_code": "bad-mime",
                    "asset_type": "audio_explanation",
                    "mime_type": "application/x-msdownload",
                    "file_size_bytes": 1024,
                    "asset_url": "/assets/audio/test.exe",
                },
                headers=self.admin_headers,
            ).status_code,
            400,
        )

        a1 = self.client.post(
            f"/api/v1/multimodal/packages/{pkg_id}/assets",
            json={
                "asset_code": "aud-te-1",
                "asset_type": "audio_explanation",
                "mime_type": "audio/mpeg",
                "file_size_bytes": 204800,
                "asset_url": "/assets/audio/force_te.mp3",
                "duration_seconds": 95,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(a1.status_code, 201)

        d1 = self.client.post(
            f"/api/v1/multimodal/packages/{pkg_id}/assets",
            json={
                "asset_code": "diag-1",
                "asset_type": "lesson_diagram",
                "mime_type": "image/svg+xml",
                "file_size_bytes": 40960,
                "asset_url": "/assets/diagrams/force_vectors.svg",
            },
            headers=self.admin_headers,
        )
        self.assertEqual(d1.status_code, 201)

        # 4. Publish package and bump version v2 (preserving v1 history)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/multimodal/packages/{pkg_id}",
                json={"availability_status": "published"},
                headers=self.admin_headers,
            ).status_code,
            200,
        )
        v2_res = self.client.patch(
            f"/api/v1/multimodal/packages/{pkg_id}",
            json={"bump_version": True, "simplified_notes": "Updated v2 notes.", "availability_status": "published"},
            headers=self.admin_headers,
        )
        self.assertEqual(v2_res.status_code, 200)
        self.assertEqual(v2_res.get_json()["package"]["version"], 2)

        versions = self.client.get(
            "/api/v1/multimodal/packages/PKG-SCI-1/versions", headers=self.stu1_headers
        )
        self.assertEqual(versions.status_code, 200)
        self.assertEqual(versions.get_json()["version_count"], 2)

        # 5. Offline manifest & incremental sync
        manifest = self.client.get(
            f"/api/v1/multimodal/packages/{pkg_id}/manifest", headers=self.stu1_headers
        )
        self.assertEqual(manifest.status_code, 200)
        m_body = manifest.get_json()["manifest"]
        self.assertEqual(m_body["components"]["audio_count"], 1)
        self.assertEqual(m_body["components"]["visual_count"], 1)
        self.assertEqual(len(m_body["manifest_checksum"]), 64)

        inc = self.client.get(
            "/api/v1/multimodal/sync/updates?since_id=0&since_version=1", headers=self.stu1_headers
        )
        self.assertEqual(inc.status_code, 200)
        self.assertEqual(inc.get_json()["update_count"], 2)

        # 6. Student records multimodal activity idempotently (cross-student 403)
        self.assertEqual(
            self.client.post(
                "/api/v1/students/stu-1/multimodal-activities",
                json={
                    "activity_event_id": "mm-act-1",
                    "package_id": pkg_id,
                    "activity_type": "audio_learning",
                    "client_timestamp": "2026-12-27T10:00:00Z",
                },
                headers=self.stu2_headers,
            ).status_code,
            403,
        )
        act1 = self.client.post(
            "/api/v1/students/stu-1/multimodal-activities",
            json={
                "activity_event_id": "mm-act-1",
                "package_id": pkg_id,
                "activity_type": "audio_learning",
                "score_percent": 90.0,
                "client_timestamp": "2026-12-27T10:00:00Z",
            },
            headers=self.stu1_headers,
        )
        self.assertEqual(act1.status_code, 201)

        act_replay = self.client.post(
            "/api/v1/students/stu-1/multimodal-activities",
            json={
                "activity_event_id": "mm-act-1",
                "package_id": pkg_id,
                "activity_type": "audio_learning",
                "client_timestamp": "2026-12-27T10:00:00Z",
            },
            headers=self.stu1_headers,
        )
        self.assertEqual(act_replay.status_code, 200)
        self.assertTrue(act_replay.get_json()["idempotent_replay"])

        act_list = self.client.get(
            "/api/v1/students/stu-1/multimodal-activities", headers=self.stu1_headers
        )
        self.assertEqual(act_list.status_code, 200)
        self.assertEqual(act_list.get_json()["pagination"]["total_records"], 1)

        # 7. Version comparison, manifest checksum verify, and multimodal health diagnostics
        cmp_res = self.client.get(
            "/api/v1/multimodal/packages/PKG-SCI-1/compare?from_version=1&to_version=2",
            headers=self.stu1_headers,
        )
        self.assertEqual(cmp_res.status_code, 200)
        self.assertIn("simplified_notes", cmp_res.get_json()["comparison"]["changed_fields"])

        verify_ok = self.client.post(
            f"/api/v1/multimodal/packages/{pkg_id}/manifest/verify",
            json={"manifest_checksum": m_body["manifest_checksum"]},
            headers=self.stu1_headers,
        )
        self.assertEqual(verify_ok.status_code, 200)
        self.assertTrue(verify_ok.get_json()["checksum_valid"])

        verify_bad = self.client.post(
            f"/api/v1/multimodal/packages/{pkg_id}/manifest/verify",
            json={"manifest_checksum": "0" * 64},
            headers=self.stu1_headers,
        )
        self.assertEqual(verify_bad.status_code, 200)
        self.assertFalse(verify_bad.get_json()["checksum_valid"])

        self.assertEqual(
            self.client.get("/api/v1/multimodal/health", headers=self.stu1_headers).status_code,
            403,
        )
        health = self.client.get("/api/v1/multimodal/health", headers=self.admin_headers)
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["multimodal_health"]["total_packages"], 2)


if __name__ == "__main__":
    unittest.main()
