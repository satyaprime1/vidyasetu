# Study Planner & Learning Goal Management Implementation (5.1)

## 1. Data Model & Indexes (`backend/database.py`)
- `study_plans`: `id`, `student_id`, `title`, `description`, `start_date`, `end_date`, `target_lessons`, `target_study_minutes`, `status`, `created_at`, `updated_at`. Index: `idx_study_plans_student_status (student_id, status, start_date DESC)`.
- `study_goals`: `id`, `student_id`, `plan_id` (FK), `daily_lesson_target`, `weekly_lesson_target`, `daily_study_minutes`, `weekly_study_minutes`, `target_quiz_score`, `is_active`, timestamps. Index: `idx_study_goals_student_active (student_id, is_active, id DESC)`.
- `study_sessions`: `id`, `student_id`, `plan_id` (FK), `lesson_id` (FK), `subject_or_topic`, `scheduled_date`, `start_time`, `planned_duration_minutes`, `status`, `started_at`, `resumed_at`, `accumulated_seconds`, `completed_at`, `actual_study_minutes`, timestamps. Indexes: `idx_study_sessions_student_date (student_id, scheduled_date, start_time, status)` and `idx_study_sessions_plan_status (plan_id, status, scheduled_date)`.

## 2. Goal, Duration & Streak Formulas (`backend/services/study_analytics.py`)
- **Lesson Completion**: Counted strictly from `learning_progress` rows where `status = 'completed'` using server-stored `COALESCE(last_accessed_at, updated_at)` UTC dates.
- **Study Minutes**: Summed strictly from `study_sessions.actual_study_minutes` on `status = 'completed'` sessions, computed server-side from UTC `started_at`/`resumed_at` -> `completed_at` and clamped by `STUDY_SESSION_MAX_MINUTES` (`480`).
- **Goal Completion %**: Average of `min(1, completed_lessons / target_lessons)` and `min(1, recorded_study_minutes / target_study_minutes)` * 100.
- **Streaks**: Consecutive UTC calendar days across the `UNION` of verified `learning_progress` completion dates and completed `study_sessions` dates.
- **Adherence %**: `completed_sessions / (completed_sessions + skipped_sessions + missed_sessions) * 100`.

## 3. Known Limitations
- Reminder timestamps (`reminder_at`) are returned in API responses for frontend scheduling; server-side push/email delivery is not implemented.
- Frontend UI (`Nihitha`) has not yet been connected to the new Study Planner endpoints.
