"""Cross-device migration tests with differing primary keys and Flask CLI."""

import json
import os
import tempfile
import unittest
from app import create_app
from database import db_session, db_transaction
from services.student_data_export import export_student_portability_package
from services.student_data_import import import_student_portability_package
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestStudentCrossDeviceMigration(unittest.TestCase):
    """Verify parent-child record mapping across installations with different PKs."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dev_a_db = os.path.join(self.temp_dir.name, "device_a.db")
        self.dev_b_db = os.path.join(self.temp_dir.name, "device_b.db")

        self.app_a = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.dev_a_db, "RATE_LIMIT_ENABLED": False}
        )
        self.app_b = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.dev_b_db, "RATE_LIMIT_ENABLED": False}
        )
        self.client_a = make_authenticated_client(self.app_a)

        # Device A: SCI-1 has id=1, MATH-1 has id=2
        with db_transaction(self.dev_a_db, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force');"
            )
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('MATH-1', 'Mathematics', 'Class 8', 'Algebra', 'Algebra');"
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');")
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'SI unit of force?', ?, 'Newton');",
                (json.dumps(["Newton", "Joule"]),),
            )

        # Device B: EXTRA has id=1, MATH-1 has id=2, SCI-1 has id=3 (different PKs!)
        with db_transaction(self.dev_b_db, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('EXTRA-1', 'English', 'Class 8', 'Extra', 'Extra');"
            )
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('MATH-1', 'Mathematics', 'Class 8', 'Algebra', 'Algebra');"
            )
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force');"
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (3, 'Force Quiz');")
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'SI unit of force?', ?, 'Newton');",
                (json.dumps(["Newton", "Joule"]),),
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_cross_device_parent_child_remapping_and_cli(self):
        # Student completes SCI-1 (id=1 on Device A) + quiz + note
        self.client_a.post(
            "/api/quiz/submit",
            json={"student_id": "stu_mig", "quiz_id": 1, "answers": {"1": "Newton"}, "sync_event_id": "qa_mig_1"},
        )
        self.client_a.post(
            "/api/progress",
            json={"student_id": "stu_mig", "lesson_id": 1, "status": "completed", "sync_event_id": "pr_mig_1"},
        )
        self.client_a.post(
            "/api/notes",
            json={"student_id": "stu_mig", "lesson_id": 1, "title": "Force Note", "body": "Body", "sync_event_id": "nt_mig_1"},
        )

        # CLI export from Device A
        pkg_file = os.path.join(self.temp_dir.name, "stu_mig.json")
        runner_a = self.app_a.test_cli_runner()
        exp_out = runner_a.invoke(args=["student-export", "--student-id", "stu_mig", "--output", pkg_file])
        self.assertEqual(exp_out.exit_code, 0)

        # CLI preview + apply import on Device B
        runner_b = self.app_b.test_cli_runner()
        prev_out = runner_b.invoke(args=["student-import-preview", "--input", pkg_file, "--student-id", "stu_mig"])
        self.assertEqual(prev_out.exit_code, 0)
        self.assertTrue(json.loads(prev_out.output)["safe_to_restore"])

        imp_out = runner_b.invoke(args=["student-import", "--input", pkg_file, "--student-id", "stu_mig", "--apply"])
        self.assertEqual(imp_out.exit_code, 0)
        self.assertEqual(json.loads(imp_out.output)["status"], "applied")

        # Verify on Device B that progress & note were remapped to SCI-1's new lesson_id=3!
        with db_session(self.dev_b_db) as conn:
            prog = conn.execute(
                "SELECT lesson_id, verified_quiz_attempt_id FROM learning_progress WHERE student_id = 'stu_mig';"
            ).fetchone()
            self.assertEqual(prog["lesson_id"], 3)
            self.assertIsNotNone(prog["verified_quiz_attempt_id"])
            note = conn.execute(
                "SELECT lesson_id FROM notes WHERE student_id = 'stu_mig';"
            ).fetchone()
            self.assertEqual(note["lesson_id"], 3)

    def test_large_migration_300_events(self):
        with db_transaction(self.dev_a_db, immediate=True) as conn:
            conn.executemany(
                "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status, lifecycle_state) "
                "VALUES (?, 'stu_lg', 'activity', 'activity', '1', '{}', '2026-12-27T04:00:00Z', 'synced', 'processed');",
                [(f"lg_mig_{i}",) for i in range(300)],
            )
        pkg = export_student_portability_package(self.dev_a_db, "stu_lg")
        res = import_student_portability_package(self.dev_b_db, pkg, apply=True)
        self.assertEqual(res["counts"]["imported"], 300)


if __name__ == "__main__":
    unittest.main()
