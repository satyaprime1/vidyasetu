"""Non-destructive SQLite database health and schema readiness diagnostics."""

from database import db_session

REQUIRED_TABLES = frozenset(
    {
        "lessons",
        "learning_progress",
        "quiz_attempts",
        "quiz_responses",
        "activity_events",
        "notes",
        "quizzes",
        "quiz_questions",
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
)


def check_database_health(db_path=None):
    """Verify connectivity, required tables, and read-only SQLite integrity."""
    with db_session(db_path) as conn:
        conn.execute("SELECT 1;").fetchone()
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
        }
        missing_tables = sorted(REQUIRED_TABLES - tables)
        if missing_tables:
            return False, {"database": "ok", "schema": "missing_tables", "integrity": "skipped"}

        integrity_row = conn.execute("PRAGMA quick_check(1);").fetchone()
        integrity_ok = bool(integrity_row and str(integrity_row[0]).lower() == "ok")
        if not integrity_ok:
            return False, {"database": "ok", "schema": "ok", "integrity": "failed"}

    return True, {"database": "ok", "schema": "ok", "integrity": "ok"}
