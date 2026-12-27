"""Comprehensive tests for Student Data Backup, Restore, and Recovery Engine."""

import json
import os
import tempfile
import unittest
from unittest.mock import patch
from app import create_app
from database import db_session, db_transaction
from services.backup_service import compute_backup_checksum, export_student_backup
from services.restore_service import (
    BackupValidationError,
    restore_student_backup,
    validate_backup_bundle,
)
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestBackupRestoreEngine(unittest.TestCase):
    """Verify backup export, SHA-256 integrity, merge/conflicts, dry-run, and CLI."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_backup_src.db")
        self.target_db_path = os.path.join(self.temp_dir.name, "test_backup_dst.db")

        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "RATE_LIMIT_ENABLED": False,
            }
        )
        self.target_app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.target_db_path,
                "RATE_LIMIT_ENABLED": False,
            }
        )
        self.client = make_authenticated_client(self.app)
        self._seed_lessons(self.db_path)
        self._seed_lessons(self.target_db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_lessons(self, path):
        with db_transaction(path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
            )
            conn.execute(
                "INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');"
            )
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'SI unit?', ?, 'Newton');",
                (json.dumps(["Newton", "Joule"]),),
            )

    def _seed_full_history_for_stu_a(self):
        self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_A",
                "quiz_id": 1,
                "answers": {"1": "Newton"},
                "sync_event_id": "qa_stuA_1",
            },
        )
        self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_A",
                "lesson_id": 1,
                "status": "completed",
                "completion_percent": 100,
                "is_revision": True,
                "activity_timestamp": "2026-12-27T01:00:00Z",
                "sync_event_id": "prog_stuA_1",
            },
        )
        self.client.post(
            "/api/notes",
            json={
                "student_id": "stu_A",
                "lesson_id": 1,
                "title": "My Force Note",
                "body": "Remember Newton",
                "language": "en",
                "sync_event_id": "note_stuA_1",
            },
        )
        # Unrelated student data that must NEVER leak into stu_A backup
        self.client.post(
            "/api/notes",
            json={
                "student_id": "stu_B",
                "lesson_id": 1,
                "title": "Private B Note",
                "body": "Secret B",
                "sync_event_id": "note_stuB_1",
            },
        )

    def test_empty_student_backup_export(self):
        bundle = export_student_backup(self.db_path, "empty_stu")
        self.assertEqual(bundle["metadata"]["student_id"], "empty_stu")
        self.assertEqual(bundle["metadata"]["record_counts"]["learning_progress"], 0)
        self.assertEqual(len(bundle["checksum"]), 64)
        validated = validate_backup_bundle(bundle, expected_student_id="empty_stu")
        self.assertTrue(validated["valid"])

    def test_complete_history_export_isolation_and_restore(self):
        self._seed_full_history_for_stu_a()
        bundle = export_student_backup(self.db_path, "stu_A")

        # Cross-student isolation in export
        notes_exported = bundle["payload"]["data"]["notes"]
        self.assertEqual(len(notes_exported), 1)
        self.assertEqual(notes_exported[0]["title"], "My Force Note")

        # Deterministic checksum
        self.assertEqual(bundle["checksum"], compute_backup_checksum(bundle["payload"]))

        # Dry-run restore does NOT mutate target DB
        dry = restore_student_backup(
            self.target_db_path, bundle, expected_student_id="stu_A", dry_run=True
        )
        self.assertTrue(dry["dry_run"])
        self.assertGreater(dry["counts"]["imported"], 0)
        with db_session(self.target_db_path) as conn:
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM notes;").fetchone()[0], 0
            )

        # Real restore into target DB
        res = restore_student_backup(
            self.target_db_path, bundle, expected_student_id="stu_A", dry_run=False
        )
        self.assertEqual(res["status"], "restored")
        self.assertGreater(res["counts"]["imported"], 0)
        self.assertEqual(res["counts"]["rejected"], 0)

        # Duplicate restore skips all existing records cleanly
        dup = restore_student_backup(
            self.target_db_path, bundle, expected_student_id="stu_A", dry_run=False
        )
        self.assertEqual(dup["counts"]["imported"], 0)
        self.assertGreater(dup["counts"]["skipped"], 0)

    def test_checksum_mismatch_malformed_version_and_cross_student_rejection(self):
        self._seed_full_history_for_stu_a()
        bundle = export_student_backup(self.db_path, "stu_A")

        # Cross-student restore rejected
        with self.assertRaises(BackupValidationError):
            validate_backup_bundle(bundle, expected_student_id="stu_B")

        # Tampered payload -> checksum mismatch
        tampered = json.loads(json.dumps(bundle))
        tampered["payload"]["data"]["notes"][0]["title"] = "Tampered"
        with self.assertRaises(BackupValidationError):
            validate_backup_bundle(tampered)

        # Unsupported version
        bad_ver = json.loads(json.dumps(bundle))
        bad_ver["payload"]["format_version"] = "9.9"
        bad_ver["checksum"] = compute_backup_checksum(bad_ver["payload"])
        with self.assertRaises(BackupValidationError):
            validate_backup_bundle(bad_ver)

        # Malformed bundle
        with self.assertRaises(BackupValidationError):
            validate_backup_bundle({"checksum": "short", "payload": {}})

    def test_conflict_resolution_preserves_newer_existing_records(self):
        self._seed_full_history_for_stu_a()
        bundle = export_student_backup(self.db_path, "stu_A")

        # Target DB already has NEWER progress at 03:00Z
        with db_transaction(self.target_db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id) "
                "VALUES ('stu_A', 1, 'completed', 100, '2026-12-27T03:00:00Z', 'newer_prog');"
            )

        res = restore_student_backup(self.target_db_path, bundle, expected_student_id="stu_A")
        self.assertEqual(res["counts"]["conflicting"], 1)
        self.assertEqual(res["details"]["conflicts"][0]["resolution"], "preserved_existing")

        with db_session(self.target_db_path) as conn:
            row = conn.execute(
                "SELECT sync_event_id FROM learning_progress WHERE student_id = 'stu_A' AND lesson_id = 1;"
            ).fetchone()
            self.assertEqual(row["sync_event_id"], "newer_prog")

    def test_foreign_key_rejection_and_transaction_rollback(self):
        self._seed_full_history_for_stu_a()
        bundle = export_student_backup(self.db_path, "stu_A")

        # Add a note referencing nonexistent lesson 999
        bundle["payload"]["data"]["notes"].append(
            {
                "lesson_id": 999,
                "title": "Bad FK",
                "body": "Missing lesson",
                "language": "en",
                "sync_event_id": "bad_fk_note",
            }
        )
        bundle["checksum"] = compute_backup_checksum(bundle["payload"])

        res = restore_student_backup(self.target_db_path, bundle)
        self.assertEqual(res["counts"]["rejected"], 1)

        # Simulate mid-transaction DB failure -> 100% rollback
        clean_db = os.path.join(self.temp_dir.name, "clean_rollback.db")
        create_app(config_overrides={"TESTING": True, "DATABASE_PATH": clean_db})
        self._seed_lessons(clean_db)
        valid_bundle = export_student_backup(self.db_path, "stu_A")
        with patch("services.restore_service.json.dumps", side_effect=RuntimeError("Disk error")):
            with self.assertRaises(RuntimeError):
                restore_student_backup(clean_db, valid_bundle)

        with db_session(clean_db) as conn:
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM quiz_attempts;").fetchone()[0], 0
            )

    def test_large_backup_and_flask_cli_commands(self):
        # Seed 250 activity events for stu_large
        with db_transaction(self.db_path, immediate=True) as conn:
            conn.executemany(
                "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status) "
                "VALUES (?, 'stu_large', 'activity', 'activity', '1', '{}', '2026-12-27T01:00:00Z', 'synced');",
                [(f"lg_bkp_{i}",) for i in range(250)],
            )

        out_file = os.path.join(self.temp_dir.name, "stu_large_backup.json")
        runner = self.app.test_cli_runner()

        exp_res = runner.invoke(
            args=["backup-export", "--student-id", "stu_large", "--output", out_file]
        )
        self.assertEqual(exp_res.exit_code, 0)
        self.assertTrue(os.path.exists(out_file))

        val_res = runner.invoke(
            args=["backup-validate", "--input", out_file, "--student-id", "stu_large"]
        )
        self.assertEqual(val_res.exit_code, 0)
        self.assertTrue(json.loads(val_res.output)["valid"])

        target_runner = self.target_app.test_cli_runner()
        dry_res = target_runner.invoke(
            args=["backup-restore", "--input", out_file, "--student-id", "stu_large", "--dry-run"]
        )
        self.assertEqual(dry_res.exit_code, 0)
        self.assertEqual(json.loads(dry_res.output)["counts"]["imported"], 250)

        real_res = target_runner.invoke(
            args=["backup-restore", "--input", out_file, "--student-id", "stu_large"]
        )
        self.assertEqual(real_res.exit_code, 0)
        self.assertEqual(json.loads(real_res.output)["counts"]["imported"], 250)


if __name__ == "__main__":
    unittest.main()
