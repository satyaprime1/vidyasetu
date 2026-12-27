# Study Planning Database Schema (`Round 7`)

Added non-destructively to `SCHEMA_STATEMENTS` in `backend/database.py` and `REQUIRED_TABLES` in `backend/services/database_health.py`:
- **`revision_schedule` table:** `id`, `student_id`, `lesson_id` (FK `lessons.id`), `plan_id` (FK `study_plans.id`), `topic`, `topic_key`, `subject`, `scheduled_date`, `interval_step`, `interval_days`, `status` (`scheduled`, `completed`, `skipped`, `missed`, `cancelled`), `notes`, `sync_event_id` (UNIQUE), `completed_at`, `actual_duration_minutes`, `created_at`, `updated_at`.
- **Indexes:** `idx_revision_schedule_student_due` and partial unique index `idx_revision_schedule_student_topic_active` (`WHERE status = 'scheduled'`).
- Existing Round 5 `study_plans`, `study_goals`, `study_sessions`, `learning_goal_milestones`, and `learning_goal_history` tables were preserved intact.
