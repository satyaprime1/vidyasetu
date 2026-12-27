import os
import sqlite3
import tempfile
import unittest

from app import create_app
from database import db_session, db_transaction, init_db
from services.data_integrity import run_integrity_audit
from services.disaster_recovery_service import (
    execute_disaster_restore,
    verify_restore_readiness,
)
from services.managed_backup_service import create_managed_backup, list_managed_backups
from services.student_data_export import export_student_portability_package


class DisasterRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "vidyasetu.db")
        self.backup_dir = os.path.join(self.tmpdir.name, "managed_backups")
        init_db(self.db_path)
        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'MATH-8-01', 'Mathematics', 'Class 8', 'Algebra', 'Lesson text')
                """
            )
            conn.execute(
                """
                INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, sync_event_id)
                VALUES ('stu-1', 1, 'completed', 100, 'sync-evt-1')
                """
            )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_verify_restore_readiness_and_execute_restore(self):
        backup = create_managed_backup(self.db_path, backup_dir=self.backup_dir)

        readiness = verify_restore_readiness(
            self.db_path, backup["backup_id"], backup_dir=self.backup_dir
        )
        self.assertTrue(readiness["ready"])

        # Confirmation required
        with self.assertRaises(ValueError):
            execute_disaster_restore(
                self.db_path, backup["backup_id"], backup_dir=self.backup_dir, confirm=False
            )

        # Mutate live DB after backup
        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (2, 'SCI-8-02', 'Science', 'Class 8', 'Extra', 'Later')
                """
            )

        restored = execute_disaster_restore(
            self.db_path, backup["backup_id"], backup_dir=self.backup_dir, confirm=True
        )
        self.assertEqual(restored["status"], "restored")
        self.assertTrue(restored["pre_restore_backup_id"])

        # Verify restored DB matches backup state (lesson 2 gone, lesson 1 present)
        with db_session(self.db_path) as conn:
            lesson_ids = [
                row[0] for row in conn.execute("SELECT id FROM lessons ORDER BY id").fetchall()
            ]
            self.assertEqual(lesson_ids, [1])
            logs = conn.execute(
                "SELECT status FROM disaster_restore_log ORDER BY id"
            ).fetchall()
            self.assertEqual([row[0] for row in logs], ["restored"])

        # Pre-restore snapshot exists on disk
        pre_restore_file = os.path.join(
            self.backup_dir, f"{restored['pre_restore_backup_id']}.sqlite"
        )
        self.assertTrue(os.path.isfile(pre_restore_file))

        # Compatibility with integrity audit and student portability export
        audit = run_integrity_audit(self.db_path)
        self.assertIn(audit["overall_status"], ("healthy", "warning"))
        pkg = export_student_portability_package(self.db_path, "stu-1")
        self.assertEqual(pkg["student_id"], "stu-1")

    def test_failed_restore_preserves_original_database(self):
        backup = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        # Corrupt backup after creation
        with open(backup["file_path"], "ab") as fh:
            fh.write(b"corrupt")

        readiness = verify_restore_readiness(
            self.db_path, backup["backup_id"], backup_dir=self.backup_dir
        )
        self.assertFalse(readiness["ready"])

        with self.assertRaises(ValueError):
            execute_disaster_restore(
                self.db_path, backup["backup_id"], backup_dir=self.backup_dir, confirm=True
            )

        with db_session(self.db_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
            self.assertEqual(count, 1)

    def test_cli_restore_check_and_db_backup_restore(self):
        backup = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        app = create_app()
        app.config.update(
            {
                "DATABASE_PATH": self.db_path,
                "MANAGED_BACKUP_DIR": self.backup_dir,
                "TESTING": True,
            }
        )
        runner = app.test_cli_runner()

        check_res = runner.invoke(
            args=["backup-restore-check", "--backup-id", backup["backup_id"]]
        )
        self.assertEqual(check_res.exit_code, 0, check_res.output)
        self.assertIn('"ready": true', check_res.output)

        no_confirm = runner.invoke(
            args=["db-backup-restore", "--backup-id", backup["backup_id"]]
        )
        self.assertNotEqual(no_confirm.exit_code, 0)

        confirm_res = runner.invoke(
            args=["db-backup-restore", "--backup-id", backup["backup_id"], "--confirm"]
        )
        self.assertEqual(confirm_res.exit_code, 0, confirm_res.output)
        self.assertIn('"status": "restored"', confirm_res.output)


if __name__ == "__main__":
    unittest.main()
