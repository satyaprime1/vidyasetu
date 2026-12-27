"""Tests for SQLite database initialization and connectivity."""

import os
import tempfile
import unittest
from database import check_db_connection, get_db_connection, init_db


class TestDatabaseInitialization(unittest.TestCase):
    """Verify SQLite schema creation and connectivity."""

    EXPECTED_TABLES = {
        "lessons",
        "learning_progress",
        "quiz_attempts",
        "activity_events",
        "notes",
        "quizzes",
        "quiz_questions",
        "quiz_responses",
        "lesson_change_log",
        "backup_history",
        "integrity_audits",
        "recovery_audit_log",
        "student_data_imports",
        "student_data_import_records",
        "managed_backups",
        "backup_retention_log",
        "disaster_restore_log",
        "auth_accounts",
        "auth_enrollment_tokens",
        "auth_sessions",
        "auth_audit_events",
        "study_plans",
        "study_goals",
        "study_sessions",
        "learning_goal_milestones",
        "learning_goal_history",
        "sync_batches",
        "revision_schedule",
        "question_bank",
        "assessments",
        "assessment_questions",
        "assessment_attempts",
        "assessment_answers",
        "assessment_reviews",
        "notification_preferences",
        "notifications",
        "background_jobs",
        "multimodal_packages",
        "multimodal_assets",
        "multimodal_activities",
        "integration_events",
        "data_retention_policies",
        "data_governance_audit",
        "learning_goals",
        "learning_journeys",
        "learning_journey_activities",
        "learning_journey_history",
        "ai_decision_records",
        "learning_interventions",
        "competency_evidence",
        "skill_passports",
        "skill_passport_entries",
        "skill_passport_history",
        "learning_groups",
        "learning_group_members",
        "learning_group_history",
        "peer_teaching_sessions",
        "socratic_discussions",
        "socratic_discussion_participants",
        "socratic_discussion_messages",
    }

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_vidyasetu.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_init_db_creates_all_required_tables(self):
        init_db(self.db_path)
        self.assertTrue(os.path.exists(self.db_path))

        conn = get_db_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
            actual_tables = {row["name"] for row in rows}
        finally:
            conn.close()

        self.assertEqual(actual_tables, self.EXPECTED_TABLES)

    def test_check_db_connection_succeeds(self):
        init_db(self.db_path)
        self.assertTrue(check_db_connection(self.db_path))

    def test_init_db_is_idempotent(self):
        init_db(self.db_path)
        init_db(self.db_path)
        self.assertTrue(check_db_connection(self.db_path))


if __name__ == "__main__":
    unittest.main()
