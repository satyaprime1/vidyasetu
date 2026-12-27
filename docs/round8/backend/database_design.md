# Round 8 Database Design

Added non-destructively in `backend/database.py` and `services/database_health.py` (`37` total tables):
1. `notification_preferences` (`student_id` PK, boolean category toggles, paired `quiet_hours_start`/`quiet_hours_end`).
2. `notifications` (`id` PK, `student_id`, `notification_type`, `priority`, `dedup_key`, `is_read`, `read_at`, `idx_notifications_student_read`, `idx_notifications_student_dedup`).
3. `background_jobs` (`id` PK, `job_type`, `student_id`, `idempotency_key` UNIQUE, `status`, `attempts`, `max_attempts`, `last_error`, `result_json`, `idx_background_jobs_status_created`).
