"""Tests for Cross-Device Student Data Import, Preview, Conflicts, and Audit Trail."""

import json
import os
import tempfile
import unittest
from unittest.mock import patch
from app import create_app
from database import db_session, db_transaction
from services.data_integrity import run_integrity_audit
from services.student_data_export import (
    compute_portability_checksum,
    export_student_portability_package,
)
from services.student_data_import import (
    DuplicatePortabilityPackageError,
    PortabilityValidationError,
    import_student_portability_package,
    preview_student_import,
)
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestStudentDataImport(unittest.TestCase):
    """Verify validation, dry-run preview, duplicate protection, conflicts, and rollback."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.src_db = os.path.join(self.temp_dir.name, "src.db")
        self.dst_db = os.path.join(self.temp_dir.name, "dst.db")
        self.src_app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.src_db, "RATE_LIMIT_ENABLED": False}
        )
        self.dst_app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.dst_db, "RATE_LIMIT_ENABLED": False}
        )
        self.src_client = make_authenticated_client(self.src_app)
        self._seed_curriculum(self.src_db)
        self._seed_curriculum(self.dst_db)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_curriculum(self, db_path):
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');")
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'SI unit?', ?, 'Newton');",
                (json.dumps(["Newton", "Joule"]),),
            )

    def _seed_source_student(self):
        self.src_client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_imp", "quiz_id": 1, "answers": {"1": "Newton"}, "sync_event_id": "qa_imp_1"},
        )
        self.src_client.post(
            "/api/progress",
            json={
                "student_id": "stu_imp",
                "lesson_id": 1,
                "status": "completed",
                "activity_timestamp": "2026-12-27T01:00:00Z",
                "sync_event_id": "pr_imp_1",
            },
        )
        self.src_client.post(
            "/api/notes",
            json={"student_id": "stu_imp", "lesson_id": 1, "title": "Note", "body": "Body", "sync_event_id": "nt_imp_1"},
        )

    def test_corrupted_and_unsupported_version_packages_rejected(self):
        self._seed_source_student()
        pkg = export_student_portability_package(self.src_db, "stu_imp")

        tampered = json.loads(json.dumps(pkg))
        tampered["data"]["notes"][0]["title"] = "Tampered"
        with self.assertRaises(PortabilityValidationError):
            preview_student_import(self.dst_db, tampered)

        bad_ver = json.loads(json.dumps(pkg))
        bad_ver["format_version"] = "2.0"
        with self.assertRaises(PortabilityValidationError):
            preview_student_import(self.dst_db, bad_ver)

        with self.assertRaises(PortabilityValidationError):
            preview_student_import(self.dst_db, pkg, target_student_id="other_stu")

    def test_dry_run_apply_duplicate_package_rejection_and_integrity_compat(self):
        self._seed_source_student()
        pkg = export_student_portability_package(self.src_db, "stu_imp")

        # Default import_student_portability_package is dry-run (zero mutations)
        preview = import_student_portability_package(self.dst_db, pkg)
        self.assertTrue(preview["dry_run"])
        self.assertTrue(preview["safe_to_restore"])
        self.assertGreater(preview["records_to_import"], 0)
        with db_session(self.dst_db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM notes;").fetchone()[0], 0)

        # Apply import
        applied = import_student_portability_package(self.dst_db, pkg, apply=True)
        self.assertFalse(applied["dry_run"])
        self.assertEqual(applied["status"], "applied")

        # Verify import audit tables populated
        with db_session(self.dst_db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM student_data_imports;").fetchone()[0], 1)
            self.assertGreater(conn.execute("SELECT COUNT(*) FROM student_data_import_records;").fetchone()[0], 0)

        # Same package cannot be imported twice
        with self.assertRaises(DuplicatePortabilityPackageError):
            import_student_portability_package(self.dst_db, pkg, apply=True)

        # Integrity audit on target DB remains healthy
        audit = run_integrity_audit(self.dst_db, persist=False)
        self.assertEqual(audit["overall_status"], "healthy")

    def test_conflict_preservation_invalid_fk_and_rollback(self):
        self._seed_source_student()
        pkg = export_student_portability_package(self.src_db, "stu_imp")

        # Target DB has NEWER progress at 03:00Z
        with db_transaction(self.dst_db, immediate=True) as conn:
            conn.execute(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id) "
                "VALUES ('stu_imp', 1, 'completed', 100, '2026-12-27T03:00:00Z', 'dst_newer_prog');"
            )

        # Add a note with unknown lesson_code
        pkg["data"]["notes"].append(
            {"source_id": 999, "lesson_code": "MISSING-99", "title": "Bad", "body": "Bad", "language": "en", "sync_event_id": "nt_bad"}
        )
        pkg["checksum"] = compute_portability_checksum(
            pkg["format_version"], pkg["schema_version"], pkg["student_id"], pkg["data"]
        )

        res = import_student_portability_package(self.dst_db, pkg, apply=True)
        self.assertEqual(res["status"], "partial")
        self.assertEqual(res["counts"]["conflicting"], 1)
        self.assertEqual(res["counts"]["rejected"], 1)

        with db_session(self.dst_db) as conn:
            self.assertEqual(
                conn.execute("SELECT sync_event_id FROM learning_progress WHERE student_id = 'stu_imp';").fetchone()[0],
                "dst_newer_prog",
            )

        # Rollback on mid-transaction failure
        clean_dst = os.path.join(self.temp_dir.name, "clean_dst.db")
        create_app(config_overrides={"TESTING": True, "DATABASE_PATH": clean_dst})
        self._seed_curriculum(clean_dst)
        pkg_clean = export_student_portability_package(self.src_db, "stu_imp")
        with patch("services.student_data_import._plan_or_apply_import", side_effect=RuntimeError("Simulated fail")):
            with self.assertRaises(RuntimeError):
                import_student_portability_package(clean_dst, pkg_clean, apply=True)
        with db_session(clean_dst) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM student_data_imports;").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
