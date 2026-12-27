# Round 7 Database Integrity & Non-Duplication

- **Zero Schema Duplication:** `learner_evidence_service.py` reads directly from existing SQLite tables (`lessons`, `learning_progress`, `quiz_attempts`, `quiz_responses`, `activity_events`, `study_sessions`, `learning_goal_milestones`, `study_goals`, `study_plans`, `notes`) using `db_session(db_path)`.
- **Unique Evidence Traceability:** Every returned record carries `evidence_id = f"{source_table}:{source_id}"`, `source_table`, `source_id`, and `sync_event_id` (where applicable), preventing duplicate representation.
- **Existing Indexes Leveraged:** Uses existing student/lesson/timestamp indexes (`idx_learning_progress_student_status`, `idx_quiz_attempts_student_attempted`, `idx_activity_events_student_ts`, `idx_study_sessions_student_date`, `idx_notes_student_updated`).
