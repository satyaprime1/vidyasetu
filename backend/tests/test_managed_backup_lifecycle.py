import os
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from app import create_app
from database import db_session, db_transaction, init_db
from services.managed_backup_service import (
    _resolve_safe_backup_path,
    create_managed_backup,
    list_managed_backups,
    run_backup_retention,
    verify_managed_backup,
)


class ManagedBackupLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "vidyasetu.db")
        self.backup_dir = os.path.join(self.tmpdir.name, "managed_backups")
        init_db(self.db_path)
        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'MATH-8-01', 'Mathematics', 'Class 8', 'Fractions', 'Content')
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

    def test_create_list_and_verify_managed_backup(self):
        created = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        self.assertEqual(created["status"], "verified")
        self.assertTrue(os.path.isfile(created["file_path"]))
        self.assertGreater(created["file_size_bytes"], 0)
        self.assertEqual(len(created["checksum_sha256"]), 64)

        listed = list_managed_backups(self.db_path)
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["backup_id"], created["backup_id"])

        verified = verify_managed_backup(
            self.db_path, created["backup_id"], backup_dir=self.backup_dir
        )
        self.assertTrue(verified["valid"])
        self.assertEqual(verified["status"], "verified")

    def test_verify_detects_corrupted_and_missing_backup(self):
        created = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        with open(created["file_path"], "ab") as fh:
            fh.write(b"corrupted-tail")

        corrupted = verify_managed_backup(
            self.db_path, created["backup_id"], backup_dir=self.backup_dir
        )
        self.assertFalse(corrupted["valid"])
        self.assertEqual(corrupted["status"], "corrupted")

        os.remove(created["file_path"])
        missing = verify_managed_backup(
            self.db_path, created["backup_id"], backup_dir=self.backup_dir
        )
        self.assertFalse(missing["valid"])
        self.assertEqual(missing["status"], "missing")

    def test_invalid_backup_id_and_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            verify_managed_backup(self.db_path, "../escape", backup_dir=self.backup_dir)

        with self.assertRaises(ValueError):
            verify_managed_backup(self.db_path, "nonexistent-id", backup_dir=self.backup_dir)

        with self.assertRaises(ValueError):
            _resolve_safe_backup_path(self.backup_dir, "../outside.db")

    def test_retention_dry_run_apply_and_last_valid_protection(self):
        b1 = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        b2 = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        b3 = create_managed_backup(self.db_path, backup_dir=self.backup_dir)

        # Make b1 and b2 older so retention order is deterministic
        with db_transaction(self.db_path) as conn:
            conn.execute(
                "UPDATE managed_backups SET created_at = '2020-01-01T00:00:00+00:00' WHERE backup_id = ?",
                (b1["backup_id"],),
            )
            conn.execute(
                "UPDATE managed_backups SET created_at = '2021-01-01T00:00:00+00:00' WHERE backup_id = ?",
                (b2["backup_id"],),
            )

        dry = run_backup_retention(
            self.db_path, backup_dir=self.backup_dir, max_count=1, max_age_days=36500, apply=False
        )
        self.assertTrue(dry["dry_run"])
        self.assertEqual(dry["actions_count"], 2)
        self.assertTrue(os.path.exists(b1["file_path"]))
        self.assertTrue(os.path.exists(b2["file_path"]))

        applied = run_backup_retention(
            self.db_path, backup_dir=self.backup_dir, max_count=1, max_age_days=36500, apply=True
        )
        self.assertFalse(applied["dry_run"])
        self.assertEqual(applied["actions_count"], 2)
        self.assertFalse(os.path.exists(b1["file_path"]))
        self.assertFalse(os.path.exists(b2["file_path"]))
        self.assertTrue(os.path.exists(b3["file_path"]))

        # Last valid backup must never be deleted even if max_age_days=1 and it is from 2020
        with db_transaction(self.db_path) as conn:
            conn.execute(
                "UPDATE managed_backups SET created_at = '2020-01-01T00:00:00+00:00' WHERE backup_id = ?",
                (b3["backup_id"],),
            )
        last_guard = run_backup_retention(
            self.db_path, backup_dir=self.backup_dir, max_count=1, max_age_days=1, apply=True
        )
        self.assertEqual(last_guard["actions_count"], 1)
        self.assertEqual(last_guard["actions"][0]["action"], "skipped_last_valid")
        self.assertTrue(os.path.exists(b3["file_path"]))

        with db_session(self.db_path) as conn:
            logs = conn.execute("SELECT COUNT(*) FROM backup_retention_log").fetchone()[0]
            self.assertGreaterEqual(logs, 4)

    def test_interrupted_temp_file_does_not_affect_listing_or_creation(self):
        os.makedirs(self.backup_dir, exist_ok=True)
        stale_tmp = Path(self.backup_dir) / "stale-interrupted.db.tmp"
        stale_tmp.write_bytes(b"partial")

        created = create_managed_backup(self.db_path, backup_dir=self.backup_dir)
        self.assertEqual(created["status"], "verified")
        listed = list_managed_backups(self.db_path)
        self.assertEqual(len(listed), 1)

    def test_concurrent_backup_creation_is_safe(self):
        results = []
        errors = []

        def _worker():
            try:
                results.append(create_managed_backup(self.db_path, backup_dir=self.backup_dir))
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        threads = [threading.Thread(target=_worker) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 3)
        self.assertEqual(len({r["backup_id"] for r in results}), 3)

    def test_cli_commands_for_managed_backups(self):
        app = create_app()
        app.config.update(
            {
                "DATABASE_PATH": self.db_path,
                "MANAGED_BACKUP_DIR": self.backup_dir,
                "TESTING": True,
            }
        )
        runner = app.test_cli_runner()

        res_create = runner.invoke(args=["backup-create"])
        self.assertEqual(res_create.exit_code, 0, res_create.output)
        self.assertIn("backup_id", res_create.output)

        backups = list_managed_backups(self.db_path)
        self.assertEqual(len(backups), 1)
        backup_id = backups[0]["backup_id"]

        res_list = runner.invoke(args=["backup-list"])
        self.assertEqual(res_list.exit_code, 0, res_list.output)
        self.assertIn(backup_id, res_list.output)

        res_verify = runner.invoke(args=["backup-verify", "--backup-id", backup_id])
        self.assertEqual(res_verify.exit_code, 0, res_verify.output)
        self.assertIn('"valid": true', res_verify.output)

        res_ret = runner.invoke(args=["backup-retention", "--dry-run"])
        self.assertEqual(res_ret.exit_code, 0, res_ret.output)
        self.assertIn('"dry_run": true', res_ret.output)


if __name__ == "__main__":
    unittest.main()
