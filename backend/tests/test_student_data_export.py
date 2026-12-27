"""Tests for Cross-Device Student Data Export Engine."""

import json
import os
import tempfile
import unittest
from app import create_app
from database import db_transaction
from services.student_data_export import (
    ExportSizeLimitError,
    export_student_portability_package,
)
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestStudentDataExport(unittest.TestCase):
    """Verify student-isolated export, deterministic SHA-256 checksums, and size limits."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_export.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "RATE_LIMIT_ENABLED": False,
            }
        )
        self.client = make_authenticated_client(self.app)
        with db_transaction(self.db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');")
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'SI unit of force?', ?, 'Newton');",
                (json.dumps(["Newton", "Joule"]),),
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_empty_student_export_and_invalid_student_id(self):
        pkg = export_student_portability_package(self.db_path, "empty_stu")
        self.assertEqual(pkg["student_id"], "empty_stu")
        self.assertEqual(pkg["record_counts"]["learning_progress"], 0)
        self.assertEqual(len(pkg["checksum"]), 64)

        with self.assertRaises(ValueError):
            export_student_portability_package(self.db_path, "   ")

    def test_cross_student_isolation_deterministic_checksum_and_no_answer_keys(self):
        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_A", "quiz_id": 1, "answers": {"1": "Newton"}, "sync_event_id": "qa_A_1"},
        )
        self.client.post(
            "/api/progress",
            json={"student_id": "stu_A", "lesson_id": 1, "status": "completed", "is_revision": True, "sync_event_id": "pr_A_1"},
        )
        self.client.post(
            "/api/notes",
            json={"student_id": "stu_A", "lesson_id": 1, "title": "Note A", "body": "Body A", "sync_event_id": "nt_A_1"},
        )
        # Unrelated student B data
        self.client.post(
            "/api/notes",
            json={"student_id": "stu_B", "lesson_id": 1, "title": "Secret B", "body": "Body B", "sync_event_id": "nt_B_1"},
        )

        pkg1 = export_student_portability_package(self.db_path, "stu_A")
        pkg2 = export_student_portability_package(self.db_path, "stu_A")

        # Identical source data produces identical checksum even with different backup_id/exported_at
        self.assertNotEqual(pkg1["backup_id"], pkg2["backup_id"])
        self.assertEqual(pkg1["checksum"], pkg2["checksum"])

        # Cross-student isolation
        self.assertEqual(len(pkg1["data"]["notes"]), 1)
        self.assertEqual(pkg1["data"]["notes"][0]["title"], "Note A")
        self.assertEqual(len(pkg1["data"]["revision_activity"]), 1)

        # Answer keys are not exposed
        serialized = json.dumps(pkg1)
        self.assertNotIn("correct_option", serialized)

    def test_max_export_size_enforced(self):
        self.client.post(
            "/api/notes",
            json={"student_id": "stu_big", "title": "Big", "body": "x" * 500, "sync_event_id": "nt_big"},
        )
        with self.assertRaises(ExportSizeLimitError):
            export_student_portability_package(self.db_path, "stu_big", max_export_bytes=100)


if __name__ == "__main__":
    unittest.main()
