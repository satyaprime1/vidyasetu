# Notification Database Design

- `notification_preferences`: `student_id` (PK), `revision_reminders_enabled`, `assessment_alerts_enabled`, `sync_alerts_enabled`, `study_plan_alerts_enabled`, `quiet_hours_start`, `quiet_hours_end`, `updated_at`.
- `notifications`: `id` (PK), `student_id`, `notification_type` (`CHECK`), `title`, `message`, `priority` (`low`, `normal`, `high`), `source_table`, `source_id`, `dedup_key`, `is_read`, `read_at`, `created_at`.
- Indexes: `idx_notifications_student_read` and `idx_notifications_student_dedup` (`UNIQUE` on `(student_id, dedup_key) WHERE dedup_key IS NOT NULL`).
