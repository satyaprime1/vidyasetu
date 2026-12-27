"""SQLite connection, schema definitions, and initialization for VidyaSetu."""

from contextlib import contextmanager
import sqlite3
from pathlib import Path
from config import Config

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS lessons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lesson_code TEXT NOT NULL UNIQUE,
        subject TEXT NOT NULL,
        grade TEXT NOT NULL DEFAULT 'Class 8',
        title TEXT NOT NULL,
        telugu_title TEXT,
        summary TEXT,
        content_en TEXT NOT NULL,
        content_te TEXT,
        version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_lessons_subject_grade
        ON lessons (subject, grade);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_lessons_subject_nocase
        ON lessons (LOWER(subject), LOWER(grade));
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_lessons_grade_nocase
        ON lessons (LOWER(grade));
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        lesson_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'not_started'
            CHECK (status IN ('not_started', 'in_progress', 'completed')),
        completion_percent INTEGER NOT NULL DEFAULT 0
            CHECK (completion_percent BETWEEN 0 AND 100),
        last_accessed_at TEXT,
        sync_event_id TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE,
        UNIQUE (student_id, lesson_id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_progress_student_status
        ON learning_progress (student_id, status);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_progress_insights
        ON learning_progress (student_id, status, completion_percent);
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        lesson_id INTEGER NOT NULL,
        score INTEGER NOT NULL CHECK (score >= 0),
        total_questions INTEGER NOT NULL CHECK (total_questions > 0),
        answers_json TEXT,
        attempted_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        sync_event_id TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student_lesson
        ON quiz_attempts (student_id, lesson_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student_attempted
        ON quiz_attempts (student_id, attempted_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS activity_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id TEXT NOT NULL,
        payload_json TEXT,
        client_timestamp TEXT NOT NULL,
        sync_status TEXT NOT NULL DEFAULT 'pending'
            CHECK (sync_status IN ('pending', 'synced', 'conflict')),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_activity_events_student_sync
        ON activity_events (student_id, sync_status);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_activity_events_client_ts
        ON activity_events (client_timestamp);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_activity_events_student_ts
        ON activity_events (student_id, client_timestamp DESC, id DESC);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_activity_events_lifecycle
        ON activity_events (student_id, lifecycle_state, processing_attempts);
    """,
    """
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        lesson_id INTEGER,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        language TEXT NOT NULL DEFAULT 'en'
            CHECK (language IN ('en', 'te', 'bilingual')),
        sync_event_id TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_notes_student_lesson
        ON notes (student_id, lesson_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_notes_student_updated
        ON notes (student_id, updated_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS quizzes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lesson_id INTEGER NOT NULL UNIQUE,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        options_json TEXT NOT NULL,
        correct_option TEXT NOT NULL,
        explanation TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_quiz_questions_quiz_id
        ON quiz_questions (quiz_id);
    """,
    """
    CREATE TABLE IF NOT EXISTS quiz_responses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        selected_option TEXT NOT NULL,
        is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (attempt_id) REFERENCES quiz_attempts (id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES quiz_questions (id) ON DELETE CASCADE,
        UNIQUE (attempt_id, question_id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_quiz_responses_attempt_id
        ON quiz_responses (attempt_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_quiz_responses_attempt_correct
        ON quiz_responses (attempt_id, is_correct);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_quiz_responses_question_correct
        ON quiz_responses (question_id, is_correct);
    """,
    """
    CREATE TABLE IF NOT EXISTS lesson_change_log (
        version INTEGER PRIMARY KEY AUTOINCREMENT,
        lesson_id INTEGER NOT NULL,
        operation TEXT NOT NULL CHECK (operation IN ('upsert', 'delete')),
        changed_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_lesson_change_log_lesson_version
        ON lesson_change_log (lesson_id, version);
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_lessons_after_insert
    AFTER INSERT ON lessons
    BEGIN
        INSERT INTO lesson_change_log (lesson_id, operation, changed_at)
        VALUES (NEW.id, 'upsert', CURRENT_TIMESTAMP);
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_lessons_after_update
    AFTER UPDATE ON lessons
    BEGIN
        INSERT INTO lesson_change_log (lesson_id, operation, changed_at)
        VALUES (NEW.id, 'upsert', CURRENT_TIMESTAMP);
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_lessons_after_delete
    AFTER DELETE ON lessons
    BEGIN
        INSERT INTO lesson_change_log (lesson_id, operation, changed_at)
        VALUES (OLD.id, 'delete', CURRENT_TIMESTAMP);
    END;
    """,
    """
    CREATE TABLE IF NOT EXISTS backup_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        backup_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        format_version TEXT NOT NULL,
        schema_version TEXT NOT NULL,
        record_counts_json TEXT NOT NULL,
        checksum_sha256 TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('created', 'validated', 'restored', 'dry_run', 'failed')),
        recorded_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_backup_history_student_created
        ON backup_history (student_id, created_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS integrity_audits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        audit_id TEXT NOT NULL UNIQUE,
        executed_at TEXT NOT NULL,
        overall_status TEXT NOT NULL CHECK (overall_status IN ('healthy', 'warning', 'critical')),
        total_records_checked INTEGER NOT NULL DEFAULT 0,
        issues_detected INTEGER NOT NULL DEFAULT 0,
        report_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_integrity_audits_executed
        ON integrity_audits (executed_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS recovery_audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recovery_id TEXT NOT NULL,
        audit_id TEXT NOT NULL,
        affected_table TEXT NOT NULL,
        affected_record_id TEXT NOT NULL,
        action_performed TEXT NOT NULL,
        previous_value_json TEXT,
        new_value_json TEXT,
        executed_at TEXT NOT NULL,
        recovery_status TEXT NOT NULL CHECK (recovery_status IN ('applied', 'rejected', 'dry_run')),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_recovery_audit_log_audit
        ON recovery_audit_log (audit_id, executed_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS student_data_imports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        backup_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        package_checksum TEXT NOT NULL,
        imported_at TEXT NOT NULL,
        import_status TEXT NOT NULL CHECK (import_status IN ('applied', 'partial', 'rejected', 'dry_run')),
        imported_count INTEGER NOT NULL DEFAULT 0,
        skipped_count INTEGER NOT NULL DEFAULT 0,
        rejected_count INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        UNIQUE (student_id, package_checksum)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_student_data_imports_student
        ON student_data_imports (student_id, imported_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS student_data_import_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        import_id INTEGER NOT NULL,
        source_table TEXT NOT NULL,
        source_record_id TEXT NOT NULL,
        target_record_id TEXT,
        import_action TEXT NOT NULL CHECK (import_action IN ('imported', 'skipped', 'conflicting', 'rejected')),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (import_id) REFERENCES student_data_imports (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_student_data_import_records_import
        ON student_data_import_records (import_id, source_table);
    """,
    """
    CREATE TABLE IF NOT EXISTS managed_backups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        backup_id TEXT NOT NULL UNIQUE,
        file_name TEXT NOT NULL UNIQUE,
        file_path TEXT NOT NULL,
        file_size_bytes INTEGER NOT NULL DEFAULT 0,
        checksum_sha256 TEXT NOT NULL,
        schema_version TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('creating', 'verified', 'corrupted', 'missing', 'restoring', 'deleted')),
        created_at TEXT NOT NULL,
        verified_at TEXT,
        deleted_at TEXT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_managed_backups_status_created
        ON managed_backups (status, created_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS backup_retention_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        retention_run_id TEXT NOT NULL,
        backup_id TEXT NOT NULL,
        action TEXT NOT NULL CHECK (action IN ('dry_run_delete', 'deleted', 'skipped_last_valid', 'skipped_restoring', 'missing_file')),
        reason TEXT NOT NULL,
        executed_at TEXT NOT NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_backup_retention_log_run
        ON backup_retention_log (retention_run_id, id ASC);
    """,
    """
    CREATE TABLE IF NOT EXISTS disaster_restore_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restore_id TEXT NOT NULL UNIQUE,
        backup_id TEXT NOT NULL,
        pre_restore_backup_id TEXT,
        status TEXT NOT NULL CHECK (status IN ('verified_ok', 'verification_failed', 'restored', 'failed_rolled_back')),
        details TEXT,
        executed_at TEXT NOT NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_disaster_restore_log_backup
        ON disaster_restore_log (backup_id, executed_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS auth_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL UNIQUE,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        failed_login_attempts INTEGER NOT NULL DEFAULT 0,
        locked_until TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        last_login_at TEXT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_auth_accounts_role_active
        ON auth_accounts (role, is_active);
    """,
    """
    CREATE TABLE IF NOT EXISTS auth_enrollment_tokens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        token_hash TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
        expires_at TEXT NOT NULL,
        consumed_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_auth_enrollment_student
        ON auth_enrollment_tokens (student_id, consumed_at);
    """,
    """
    CREATE TABLE IF NOT EXISTS auth_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_id INTEGER NOT NULL,
        token_hash TEXT NOT NULL UNIQUE,
        token_type TEXT NOT NULL CHECK (token_type IN ('access', 'refresh')),
        token_family_id TEXT NOT NULL,
        issued_at TEXT NOT NULL,
        expires_at TEXT NOT NULL,
        revoked_at TEXT,
        replaced_by TEXT,
        last_used_at TEXT,
        FOREIGN KEY (account_id) REFERENCES auth_accounts (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_auth_sessions_account_family
        ON auth_sessions (account_id, token_family_id, token_type);
    """,
    """
    CREATE TABLE IF NOT EXISTS auth_audit_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_id INTEGER,
        student_id TEXT,
        event_type TEXT NOT NULL,
        success INTEGER NOT NULL CHECK (success IN (0, 1)),
        request_id TEXT,
        metadata_json TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (account_id) REFERENCES auth_accounts (id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_auth_audit_events_account_created
        ON auth_audit_events (account_id, created_at DESC, id DESC);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_auth_audit_events_type_created
        ON auth_audit_events (event_type, created_at DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS study_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        target_lessons INTEGER NOT NULL CHECK (target_lessons >= 1),
        target_study_minutes INTEGER NOT NULL CHECK (target_study_minutes >= 5),
        status TEXT NOT NULL DEFAULT 'active'
            CHECK (status IN ('active', 'completed', 'paused', 'archived')),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_study_plans_student_status
        ON study_plans (student_id, status, start_date DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS study_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        plan_id INTEGER,
        daily_lesson_target INTEGER NOT NULL DEFAULT 1 CHECK (daily_lesson_target >= 1),
        weekly_lesson_target INTEGER NOT NULL DEFAULT 5 CHECK (weekly_lesson_target >= 1),
        daily_study_minutes INTEGER NOT NULL DEFAULT 30 CHECK (daily_study_minutes >= 5),
        weekly_study_minutes INTEGER NOT NULL DEFAULT 180 CHECK (weekly_study_minutes >= 5),
        target_quiz_score INTEGER CHECK (target_quiz_score IS NULL OR (target_quiz_score BETWEEN 0 AND 100)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (plan_id) REFERENCES study_plans (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_study_goals_student_active
        ON study_goals (student_id, is_active, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS study_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        plan_id INTEGER NOT NULL,
        lesson_id INTEGER,
        subject_or_topic TEXT NOT NULL,
        scheduled_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        planned_duration_minutes INTEGER NOT NULL CHECK (planned_duration_minutes >= 5),
        status TEXT NOT NULL DEFAULT 'scheduled'
            CHECK (status IN ('scheduled', 'in_progress', 'paused', 'completed', 'skipped', 'cancelled')),
        started_at TEXT,
        resumed_at TEXT,
        accumulated_seconds INTEGER NOT NULL DEFAULT 0,
        completed_at TEXT,
        actual_study_minutes INTEGER,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (plan_id) REFERENCES study_plans (id) ON DELETE CASCADE,
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_study_sessions_student_date
        ON study_sessions (student_id, scheduled_date, start_time, status);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_study_sessions_plan_status
        ON study_sessions (plan_id, status, scheduled_date);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_goal_milestones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        title TEXT NOT NULL,
        target_value INTEGER NOT NULL DEFAULT 1 CHECK (target_value >= 1),
        current_value INTEGER NOT NULL DEFAULT 0 CHECK (current_value >= 0),
        is_completed INTEGER NOT NULL DEFAULT 0 CHECK (is_completed IN (0, 1)),
        completed_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (goal_id) REFERENCES study_goals (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_goal_milestones_goal
        ON learning_goal_milestones (goal_id, is_completed, id ASC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_goal_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        previous_status TEXT,
        new_status TEXT,
        progress_percent REAL,
        details TEXT,
        recorded_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (goal_id) REFERENCES study_goals (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_goal_history_goal_recorded
        ON learning_goal_history (goal_id, recorded_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS sync_batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        client_batch_id TEXT,
        total_events INTEGER NOT NULL CHECK (total_events >= 0),
        applied_count INTEGER NOT NULL DEFAULT 0,
        duplicate_count INTEGER NOT NULL DEFAULT 0,
        conflict_count INTEGER NOT NULL DEFAULT 0,
        rejected_count INTEGER NOT NULL DEFAULT 0,
        overall_status TEXT NOT NULL CHECK (overall_status IN ('success', 'partial', 'conflict', 'error')),
        duration_ms REAL NOT NULL DEFAULT 0.0,
        request_id TEXT,
        created_at TEXT NOT NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_sync_batches_student_created
        ON sync_batches (student_id, created_at DESC, id DESC);
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_sync_batches_client_id
        ON sync_batches (student_id, client_batch_id)
        WHERE client_batch_id IS NOT NULL;
    """,
    """
    CREATE TABLE IF NOT EXISTS revision_schedule (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        lesson_id INTEGER,
        plan_id INTEGER,
        topic TEXT NOT NULL,
        topic_key TEXT NOT NULL,
        subject TEXT,
        scheduled_date TEXT NOT NULL,
        interval_step INTEGER NOT NULL DEFAULT 1 CHECK (interval_step >= 1),
        interval_days INTEGER NOT NULL DEFAULT 1 CHECK (interval_days >= 1),
        status TEXT NOT NULL DEFAULT 'scheduled'
            CHECK (status IN ('scheduled', 'completed', 'skipped', 'missed', 'cancelled')),
        notes TEXT,
        sync_event_id TEXT UNIQUE,
        completed_at TEXT,
        actual_duration_minutes INTEGER CHECK (actual_duration_minutes IS NULL OR actual_duration_minutes >= 1),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE SET NULL,
        FOREIGN KEY (plan_id) REFERENCES study_plans (id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_revision_schedule_student_due
        ON revision_schedule (student_id, status, scheduled_date ASC, id ASC);
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_revision_schedule_student_topic_active
        ON revision_schedule (student_id, topic_key)
        WHERE status = 'scheduled';
    """,
    """
    CREATE TABLE IF NOT EXISTS question_bank (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject TEXT NOT NULL,
        topic TEXT NOT NULL,
        question_type TEXT NOT NULL
            CHECK (question_type IN ('mcq', 'multiple_choice', 'true_false', 'short_answer', 'descriptive')),
        difficulty TEXT NOT NULL DEFAULT 'medium'
            CHECK (difficulty IN ('easy', 'medium', 'hard')),
        question_text TEXT NOT NULL,
        options_json TEXT,
        correct_answer TEXT,
        marks INTEGER NOT NULL DEFAULT 1 CHECK (marks >= 1),
        explanation TEXT,
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        created_by TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_question_bank_filter
        ON question_bank (is_active, subject, topic, difficulty);
    """,
    """
    CREATE TABLE IF NOT EXISTS assessments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        subject TEXT NOT NULL,
        topic TEXT,
        instructions TEXT,
        max_marks INTEGER NOT NULL DEFAULT 0 CHECK (max_marks >= 0),
        duration_minutes INTEGER NOT NULL DEFAULT 30 CHECK (duration_minutes >= 1),
        attempt_limit INTEGER NOT NULL DEFAULT 1 CHECK (attempt_limit >= 1),
        available_from TEXT,
        available_until TEXT,
        status TEXT NOT NULL DEFAULT 'draft'
            CHECK (status IN ('draft', 'published', 'active', 'closed', 'archived')),
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        blueprint_json TEXT,
        created_by TEXT,
        published_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_assessments_status_subject
        ON assessments (status, subject, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS assessment_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        assessment_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        question_version INTEGER NOT NULL DEFAULT 1,
        section_name TEXT NOT NULL DEFAULT 'General',
        question_order INTEGER NOT NULL DEFAULT 1,
        marks INTEGER NOT NULL DEFAULT 1 CHECK (marks >= 1),
        question_snapshot_json TEXT NOT NULL,
        FOREIGN KEY (assessment_id) REFERENCES assessments (id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES question_bank (id) ON DELETE RESTRICT,
        UNIQUE (assessment_id, question_id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_assessment_questions_order
        ON assessment_questions (assessment_id, question_order ASC, id ASC);
    """,
    """
    CREATE TABLE IF NOT EXISTS assessment_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        assessment_id INTEGER NOT NULL,
        assessment_version INTEGER NOT NULL DEFAULT 1,
        student_id TEXT NOT NULL,
        attempt_number INTEGER NOT NULL DEFAULT 1 CHECK (attempt_number >= 1),
        status TEXT NOT NULL DEFAULT 'in_progress'
            CHECK (status IN ('in_progress', 'submitted', 'partially_evaluated', 'evaluated', 'published')),
        started_at TEXT NOT NULL,
        submitted_at TEXT,
        published_at TEXT,
        awarded_marks REAL,
        max_marks INTEGER NOT NULL DEFAULT 0,
        percentage REAL,
        sync_event_id TEXT UNIQUE,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (assessment_id) REFERENCES assessments (id) ON DELETE CASCADE,
        UNIQUE (assessment_id, student_id, attempt_number)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_assessment_attempts_student
        ON assessment_attempts (student_id, assessment_id, status);
    """,
    """
    CREATE TABLE IF NOT EXISTS assessment_answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        answer_text TEXT NOT NULL,
        awarded_marks REAL,
        max_marks INTEGER NOT NULL DEFAULT 1,
        evaluation_status TEXT NOT NULL DEFAULT 'pending_evaluation'
            CHECK (evaluation_status IN ('pending_evaluation', 'auto_evaluated', 'manually_evaluated', 'requires_review', 'finalised')),
        evaluator_id TEXT,
        feedback TEXT,
        sync_event_id TEXT UNIQUE,
        evaluated_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (attempt_id) REFERENCES assessment_attempts (id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES question_bank (id) ON DELETE RESTRICT,
        UNIQUE (attempt_id, question_id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_assessment_answers_attempt_eval
        ON assessment_answers (attempt_id, evaluation_status);
    """,
    """
    CREATE TABLE IF NOT EXISTS assessment_reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        reason TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending'
            CHECK (status IN ('pending', 'approved', 'rejected')),
        previous_marks REAL,
        revised_marks REAL,
        reviewer_id TEXT,
        decision_notes TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        resolved_at TEXT,
        FOREIGN KEY (attempt_id) REFERENCES assessment_attempts (id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES question_bank (id) ON DELETE RESTRICT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_assessment_reviews_attempt
        ON assessment_reviews (attempt_id, status, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS notification_preferences (
        student_id TEXT PRIMARY KEY,
        revision_reminders_enabled INTEGER NOT NULL DEFAULT 1 CHECK (revision_reminders_enabled IN (0, 1)),
        assessment_alerts_enabled INTEGER NOT NULL DEFAULT 1 CHECK (assessment_alerts_enabled IN (0, 1)),
        sync_alerts_enabled INTEGER NOT NULL DEFAULT 1 CHECK (sync_alerts_enabled IN (0, 1)),
        study_plan_alerts_enabled INTEGER NOT NULL DEFAULT 1 CHECK (study_plan_alerts_enabled IN (0, 1)),
        quiet_hours_start TEXT,
        quiet_hours_end TEXT,
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        notification_type TEXT NOT NULL
            CHECK (notification_type IN ('revision_due', 'assessment_published', 'review_resolved', 'sync_conflict', 'study_plan_reminder', 'system')),
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high')),
        source_table TEXT,
        source_id INTEGER,
        dedup_key TEXT,
        is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
        read_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_notifications_student_read
        ON notifications (student_id, is_read, created_at DESC, id DESC);
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_notifications_student_dedup
        ON notifications (student_id, dedup_key)
        WHERE dedup_key IS NOT NULL;
    """,
    """
    CREATE TABLE IF NOT EXISTS background_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_type TEXT NOT NULL
            CHECK (job_type IN ('notification_sync', 'evidence_quality_scan', 'study_plan_analytics')),
        student_id TEXT,
        idempotency_key TEXT UNIQUE,
        payload_json TEXT,
        status TEXT NOT NULL DEFAULT 'queued'
            CHECK (status IN ('queued', 'running', 'completed', 'failed', 'cancelled')),
        attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
        max_attempts INTEGER NOT NULL DEFAULT 3 CHECK (max_attempts >= 1 AND max_attempts <= 10),
        last_error TEXT,
        result_json TEXT,
        scheduled_for TEXT,
        started_at TEXT,
        completed_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_background_jobs_status_created
        ON background_jobs (status, created_at ASC, id ASC);
    """,
    """
    CREATE TABLE IF NOT EXISTS multimodal_packages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        package_code TEXT NOT NULL,
        lesson_id INTEGER NOT NULL,
        student_id TEXT,
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        simplified_notes TEXT,
        detailed_explanation TEXT,
        content_en TEXT,
        content_te TEXT,
        learning_objectives_json TEXT,
        interactive_activities_json TEXT,
        source_references_json TEXT,
        validation_status TEXT NOT NULL DEFAULT 'validated'
            CHECK (validation_status IN ('pending', 'validated', 'incomplete', 'rejected')),
        availability_status TEXT NOT NULL DEFAULT 'draft'
            CHECK (availability_status IN ('draft', 'published', 'archived')),
        manifest_checksum TEXT NOT NULL,
        created_by TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE,
        UNIQUE (package_code, version)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_multimodal_packages_lesson_status
        ON multimodal_packages (lesson_id, availability_status, version DESC);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_multimodal_packages_avail_id
        ON multimodal_packages (availability_status, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS multimodal_assets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        package_id INTEGER NOT NULL,
        lesson_id INTEGER NOT NULL,
        asset_code TEXT NOT NULL,
        asset_type TEXT NOT NULL
            CHECK (asset_type IN ('audio_explanation', 'lesson_diagram', 'illustration', 'visual_material')),
        mime_type TEXT NOT NULL,
        file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes >= 1 AND file_size_bytes <= 52428800),
        asset_url TEXT NOT NULL,
        checksum_sha256 TEXT,
        duration_seconds INTEGER CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        availability_status TEXT NOT NULL DEFAULT 'available'
            CHECK (availability_status IN ('available', 'unavailable', 'archived')),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (package_id) REFERENCES multimodal_packages (id) ON DELETE CASCADE,
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE,
        UNIQUE (package_id, asset_code)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_multimodal_assets_package
        ON multimodal_assets (package_id, asset_type, availability_status);
    """,
    """
    CREATE TABLE IF NOT EXISTS multimodal_activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        activity_event_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        lesson_id INTEGER NOT NULL,
        package_id INTEGER NOT NULL,
        package_version INTEGER NOT NULL CHECK (package_version >= 1),
        activity_type TEXT NOT NULL
            CHECK (activity_type IN ('interactive_task', 'comprehension', 'audio_learning', 'visual_interpretation', 'practice')),
        response_json TEXT,
        completion_status TEXT NOT NULL DEFAULT 'completed'
            CHECK (completion_status IN ('started', 'in_progress', 'completed')),
        score_percent REAL CHECK (score_percent IS NULL OR (score_percent >= 0 AND score_percent <= 100)),
        client_timestamp TEXT NOT NULL,
        sync_status TEXT NOT NULL DEFAULT 'synced'
            CHECK (sync_status IN ('pending', 'synced', 'conflict')),
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
        FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE,
        FOREIGN KEY (package_id) REFERENCES multimodal_packages (id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_multimodal_activities_student
        ON multimodal_activities (student_id, package_id, client_timestamp DESC);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_multimodal_activities_student_ts
        ON multimodal_activities (student_id, client_timestamp DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS integration_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT UNIQUE,
        provider_name TEXT NOT NULL,
        operation TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('success', 'failure', 'timeout', 'recovered')),
        latency_ms REAL NOT NULL DEFAULT 0.0 CHECK (latency_ms >= 0.0),
        error_category TEXT,
        error_message TEXT,
        retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
        is_resolved INTEGER NOT NULL DEFAULT 0 CHECK (is_resolved IN (0, 1)),
        resolution_notes TEXT,
        resolved_at TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_integration_events_provider_status
        ON integration_events (provider_name, status, created_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS data_retention_policies (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        activity_events_retention_days INTEGER NOT NULL DEFAULT 365 CHECK (activity_events_retention_days >= 30),
        notifications_retention_days INTEGER NOT NULL DEFAULT 180 CHECK (notifications_retention_days >= 7),
        background_jobs_retention_days INTEGER NOT NULL DEFAULT 90 CHECK (background_jobs_retention_days >= 7),
        preserve_completed_assessments INTEGER NOT NULL DEFAULT 1 CHECK (preserve_completed_assessments IN (0, 1)),
        updated_by TEXT,
        updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS data_governance_audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor_id TEXT NOT NULL,
        student_id TEXT,
        action TEXT NOT NULL,
        resource_type TEXT NOT NULL,
        details_json TEXT,
        created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_data_governance_audit_student
        ON data_governance_audit (student_id, created_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal_code TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        title TEXT NOT NULL,
        subject TEXT,
        priority INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'active'
            CHECK (status IN ('active', 'paused', 'completed', 'cancelled')),
        target_date TEXT,
        target_info_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_goals_student_status
        ON learning_goals (student_id, status, priority ASC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_journeys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        journey_code TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        goal_id INTEGER,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT NOT NULL DEFAULT 'CREATED'
            CHECK (status IN ('CREATED', 'ACTIVE', 'PAUSED', 'COMPLETED', 'CANCELLED')),
        version INTEGER NOT NULL DEFAULT 1,
        idempotency_key TEXT UNIQUE,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        completed_at TEXT,
        FOREIGN KEY (goal_id) REFERENCES learning_goals(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_journeys_student_status
        ON learning_journeys (student_id, status, updated_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_journey_activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        journey_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        activity_type TEXT NOT NULL
            CHECK (activity_type IN (
                'lesson_reading',
                'simplified_explanation',
                'telugu_explanation',
                'audio_explanation',
                'visual_diagram',
                'interactive_activity',
                'practice_quiz',
                'revision_session',
                'formal_assessment',
                'ai_tutor_session',
                'offline_package_study'
            )),
        title TEXT NOT NULL,
        lesson_id INTEGER,
        assessment_id INTEGER,
        sequence_number INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending'
            CHECK (status IN ('pending', 'active', 'completed', 'skipped', 'cancelled')),
        activity_event_id TEXT UNIQUE,
        payload_json TEXT NOT NULL DEFAULT '{}',
        outcome_json TEXT NOT NULL DEFAULT '{}',
        started_at TEXT,
        completed_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (journey_id, sequence_number),
        FOREIGN KEY (journey_id) REFERENCES learning_journeys(id) ON DELETE CASCADE,
        FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL,
        FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_journey_activities_journey_seq
        ON learning_journey_activities (journey_id, sequence_number ASC);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_journey_activities_student_status
        ON learning_journey_activities (student_id, status, updated_at DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_journey_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        journey_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        version INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        previous_status TEXT,
        new_status TEXT,
        actor_type TEXT NOT NULL DEFAULT 'system',
        details_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (journey_id) REFERENCES learning_journeys(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_journey_history_journey_ver
        ON learning_journey_history (journey_id, version DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS ai_decision_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        decision_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        journey_id INTEGER,
        activity_id INTEGER,
        selected_action TEXT NOT NULL,
        selected_ai_module TEXT NOT NULL,
        rationale_summary TEXT,
        evidence_refs_json TEXT NOT NULL DEFAULT '[]',
        execution_status TEXT NOT NULL DEFAULT 'recorded',
        decided_at TEXT NOT NULL DEFAULT (datetime('now')),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (journey_id) REFERENCES learning_journeys(id) ON DELETE SET NULL,
        FOREIGN KEY (activity_id) REFERENCES learning_journey_activities(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_ai_decision_records_student
        ON ai_decision_records (student_id, decided_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_interventions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        intervention_id TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        journey_id INTEGER,
        activity_id INTEGER,
        starting_assessment_id INTEGER,
        subsequent_assessment_id INTEGER,
        status TEXT NOT NULL DEFAULT 'active'
            CHECK (status IN ('active', 'completed', 'cancelled')),
        outcome_status TEXT NOT NULL DEFAULT 'pending'
            CHECK (outcome_status IN ('pending', 'improved', 'unchanged', 'declined', 'inconclusive')),
        outcome_metrics_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        completed_at TEXT,
        FOREIGN KEY (journey_id) REFERENCES learning_journeys(id) ON DELETE SET NULL,
        FOREIGN KEY (activity_id) REFERENCES learning_journey_activities(id) ON DELETE SET NULL,
        FOREIGN KEY (starting_assessment_id) REFERENCES assessments(id) ON DELETE SET NULL,
        FOREIGN KEY (subsequent_assessment_id) REFERENCES assessments(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_interventions_student
        ON learning_interventions (student_id, status, created_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS competency_evidence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        evidence_uid TEXT NOT NULL UNIQUE,
        student_id TEXT NOT NULL,
        competency_code TEXT NOT NULL,
        competency_name TEXT NOT NULL,
        source_module TEXT NOT NULL,
        source_record_id TEXT NOT NULL,
        assessment_id INTEGER,
        lesson_id INTEGER,
        verification_status TEXT NOT NULL DEFAULT 'pending'
            CHECK (verification_status IN ('pending', 'verified', 'rejected', 'ai_inferred')),
        verified_by TEXT,
        verified_at TEXT,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (student_id, competency_code, source_module, source_record_id),
        FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE SET NULL,
        FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_competency_evidence_student_comp
        ON competency_evidence (student_id, competency_code, recorded_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS skill_passports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL UNIQUE,
        passport_code TEXT NOT NULL UNIQUE,
        summary_json TEXT NOT NULL DEFAULT '{}',
        version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS skill_passport_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        passport_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        competency_code TEXT NOT NULL,
        title TEXT NOT NULL,
        claim_type TEXT NOT NULL
            CHECK (claim_type IN (
                'backend_evidence',
                'authorised_competency_assessment',
                'ai_inferred_competency',
                'verified_achievement'
            )),
        verification_status TEXT NOT NULL DEFAULT 'unverified'
            CHECK (verification_status IN ('unverified', 'pending_verification', 'verified', 'revoked')),
        evidence_refs_json TEXT NOT NULL DEFAULT '[]',
        source_module TEXT,
        source_record_id TEXT,
        verified_by TEXT,
        verified_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (passport_id, competency_code, claim_type),
        FOREIGN KEY (passport_id) REFERENCES skill_passports(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_skill_passport_entries_student
        ON skill_passport_entries (student_id, verification_status, updated_at DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS skill_passport_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        passport_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        version INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        entry_id INTEGER,
        details_json TEXT NOT NULL DEFAULT '{}',
        actor_id TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (passport_id) REFERENCES skill_passports(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_skill_passport_history_passport
        ON skill_passport_history (passport_id, version DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        description TEXT,
        subject TEXT,
        lesson_id INTEGER,
        owner_student_id TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active'
            CHECK (status IN ('active', 'archived', 'closed')),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_groups_owner_status
        ON learning_groups (owner_student_id, status, updated_at DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_group_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'member'
            CHECK (role IN ('owner', 'facilitator', 'member')),
        status TEXT NOT NULL DEFAULT 'active'
            CHECK (status IN ('active', 'removed', 'left')),
        joined_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (group_id, student_id),
        FOREIGN KEY (group_id) REFERENCES learning_groups(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_group_members_student
        ON learning_group_members (student_id, status, group_id);
    """,
    """
    CREATE TABLE IF NOT EXISTS learning_group_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        previous_role TEXT,
        new_role TEXT,
        details_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (group_id) REFERENCES learning_groups(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_learning_group_history_group
        ON learning_group_history (group_id, created_at DESC, id DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS peer_teaching_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_code TEXT NOT NULL UNIQUE,
        group_id INTEGER,
        teacher_student_id TEXT NOT NULL,
        learner_student_id TEXT NOT NULL,
        lesson_id INTEGER,
        topic TEXT,
        description TEXT,
        status TEXT NOT NULL DEFAULT 'scheduled'
            CHECK (status IN ('scheduled', 'active', 'completed', 'cancelled')),
        scheduled_at TEXT,
        completed_at TEXT,
        evidence_refs_json TEXT NOT NULL DEFAULT '[]',
        feedback_json TEXT NOT NULL DEFAULT '{}',
        idempotency_key TEXT UNIQUE,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (group_id) REFERENCES learning_groups(id) ON DELETE SET NULL,
        FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_peer_teaching_participants
        ON peer_teaching_sessions (teacher_student_id, learner_student_id, status, created_at DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS socratic_discussions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_code TEXT NOT NULL UNIQUE,
        group_id INTEGER,
        created_by TEXT NOT NULL,
        lesson_id INTEGER,
        topic TEXT,
        question_ref TEXT,
        title TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open'
            CHECK (status IN ('open', 'closed', 'archived')),
        moderation_status TEXT NOT NULL DEFAULT 'clean'
            CHECK (moderation_status IN ('clean', 'flagged', 'moderated')),
        evidence_refs_json TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        closed_at TEXT,
        FOREIGN KEY (group_id) REFERENCES learning_groups(id) ON DELETE SET NULL,
        FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_socratic_discussions_group_status
        ON socratic_discussions (group_id, status, updated_at DESC);
    """,
    """
    CREATE TABLE IF NOT EXISTS socratic_discussion_participants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_id INTEGER NOT NULL,
        student_id TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'participant'
            CHECK (role IN ('participant', 'facilitator', 'ai_guide')),
        joined_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (discussion_id, student_id),
        FOREIGN KEY (discussion_id) REFERENCES socratic_discussions(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS socratic_discussion_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_id INTEGER NOT NULL,
        sender_id TEXT NOT NULL,
        sender_role TEXT NOT NULL DEFAULT 'student'
            CHECK (sender_role IN ('student', 'facilitator', 'ai_guide', 'system')),
        content TEXT NOT NULL,
        moderation_status TEXT NOT NULL DEFAULT 'visible'
            CHECK (moderation_status IN ('visible', 'flagged', 'hidden')),
        moderation_reason TEXT,
        evidence_refs_json TEXT NOT NULL DEFAULT '[]',
        idempotency_key TEXT UNIQUE,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (discussion_id) REFERENCES socratic_discussions(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_socratic_messages_discussion_time
        ON socratic_discussion_messages (discussion_id, created_at ASC, id ASC);
    """,
]

ADDITIVE_COLUMN_MIGRATIONS = [
    (
        "learning_progress",
        "verified_quiz_attempt_id",
        "ALTER TABLE learning_progress ADD COLUMN verified_quiz_attempt_id INTEGER REFERENCES quiz_attempts (id) ON DELETE SET NULL;",
    ),
    (
        "learning_progress",
        "revision_count",
        "ALTER TABLE learning_progress ADD COLUMN revision_count INTEGER NOT NULL DEFAULT 0;",
    ),
    (
        "quiz_attempts",
        "quiz_id",
        "ALTER TABLE quiz_attempts ADD COLUMN quiz_id INTEGER REFERENCES quizzes (id) ON DELETE SET NULL;",
    ),
    (
        "study_goals",
        "title",
        "ALTER TABLE study_goals ADD COLUMN title TEXT;",
    ),
    (
        "study_goals",
        "deadline",
        "ALTER TABLE study_goals ADD COLUMN deadline TEXT;",
    ),
    (
        "study_goals",
        "status",
        "ALTER TABLE study_goals ADD COLUMN status TEXT NOT NULL DEFAULT 'active';",
    ),
    (
        "study_goals",
        "completed_at",
        "ALTER TABLE study_goals ADD COLUMN completed_at TEXT;",
    ),
    (
        "quizzes",
        "subject",
        "ALTER TABLE quizzes ADD COLUMN subject TEXT;",
    ),
    (
        "quizzes",
        "difficulty",
        "ALTER TABLE quizzes ADD COLUMN difficulty TEXT;",
    ),
    (
        "quizzes",
        "source",
        "ALTER TABLE quizzes ADD COLUMN source TEXT NOT NULL DEFAULT 'manual';",
    ),
    (
        "quiz_questions",
        "question_type",
        "ALTER TABLE quiz_questions ADD COLUMN question_type TEXT NOT NULL DEFAULT 'mcq';",
    ),
    (
        "activity_events",
        "conflict_reason",
        "ALTER TABLE activity_events ADD COLUMN conflict_reason TEXT;",
    ),
    (
        "activity_events",
        "payload_hash",
        "ALTER TABLE activity_events ADD COLUMN payload_hash TEXT;",
    ),
    (
        "activity_events",
        "lifecycle_state",
        "ALTER TABLE activity_events ADD COLUMN lifecycle_state TEXT NOT NULL DEFAULT 'processed';",
    ),
    (
        "activity_events",
        "processing_attempts",
        "ALTER TABLE activity_events ADD COLUMN processing_attempts INTEGER NOT NULL DEFAULT 0;",
    ),
    (
        "activity_events",
        "received_at",
        "ALTER TABLE activity_events ADD COLUMN received_at TEXT;",
    ),
    (
        "activity_events",
        "last_attempt_at",
        "ALTER TABLE activity_events ADD COLUMN last_attempt_at TEXT;",
    ),
    (
        "activity_events",
        "processed_at",
        "ALTER TABLE activity_events ADD COLUMN processed_at TEXT;",
    ),
    (
        "activity_events",
        "last_error_code",
        "ALTER TABLE activity_events ADD COLUMN last_error_code TEXT;",
    ),
]


def _apply_additive_migrations(conn):
    """Safely add Round 2 columns to existing Round 1 tables if missing."""
    for table_name, column_name, ddl in ADDITIVE_COLUMN_MIGRATIONS:
        existing_columns = {
            row["name"]
            for row in conn.execute(f"PRAGMA table_info({table_name});").fetchall()
        }
        if column_name not in existing_columns:
            conn.execute(ddl)


def _backfill_lesson_change_log(conn):
    """Idempotently seed lesson_change_log for pre-existing lessons lacking history."""
    conn.execute(
        """
        INSERT INTO lesson_change_log (lesson_id, operation, changed_at)
        SELECT l.id, 'upsert', COALESCE(l.updated_at, l.created_at, CURRENT_TIMESTAMP)
        FROM lessons l
        WHERE NOT EXISTS (
            SELECT 1 FROM lesson_change_log lcl WHERE lcl.lesson_id = l.id
        )
        ORDER BY l.id ASC;
        """
    )


def get_db_connection(db_path=None):
    """Open a SQLite connection with WAL-friendly pragmas and dict-like rows."""
    target_path = db_path or Config.DATABASE_PATH
    conn = sqlite3.connect(
        target_path,
        timeout=getattr(Config, "SQLITE_TIMEOUT_SECONDS", 30.0),
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA temp_store = MEMORY;")
    conn.execute("PRAGMA cache_size = -16000;")
    return conn


@contextmanager
def db_session(db_path=None):
    """Context manager guaranteeing SQLite connection cleanup."""
    conn = get_db_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def db_transaction(db_path=None, immediate=False):
    """Context manager providing explicit commit/rollback and guaranteed cleanup."""
    conn = get_db_connection(db_path)
    try:
        if immediate:
            conn.execute("BEGIN IMMEDIATE;")
        else:
            conn.execute("BEGIN;")
        yield conn
        conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path=None):
    """Create the SQLite database file and required tables if they do not exist."""
    target_path = Path(db_path or Config.DATABASE_PATH)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    conn = get_db_connection(str(target_path))
    try:
        if str(target_path) != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL;")
        with conn:
            for statement in SCHEMA_STATEMENTS:
                if "idx_activity_events_lifecycle" in statement:
                    continue
                conn.execute(statement)
            _apply_additive_migrations(conn)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_activity_events_lifecycle "
                "ON activity_events (student_id, lifecycle_state, processing_attempts);"
            )
            _backfill_lesson_change_log(conn)
    finally:
        conn.close()


def check_db_connection(db_path=None):
    """Verify SQLite connectivity by executing a lightweight query."""
    conn = get_db_connection(db_path)
    try:
        conn.execute("SELECT 1;").fetchone()
    finally:
        conn.close()
    return True
