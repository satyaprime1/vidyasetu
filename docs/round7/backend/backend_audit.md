# VidyaSetu Round 7 Backend Audit

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Date:** 2026-12-27  

## 1. Purpose
Audit all existing learning data sources, schemas, indexes, authorization boundaries, and API contracts in `E:\vidyasetu-saicharan\backend` before implementing the first major Round 7 backend capability: **Unified Learner Evidence Service**.

## 2. Existing Student Learning Data Sources Verified in `backend/database.py`

| Table | Primary / Unique Keys | Relevant Columns | Existing Indexes |
|---|---|---|---|
| `lessons` | `id`, `lesson_code` (UNIQUE) | `subject`, `grade`, `title`, `telugu_title`, `version` | `idx_lessons_subject_grade`, `idx_lessons_subject_nocase`, `idx_lessons_grade_nocase` |
| `learning_progress` | `id`, `sync_event_id` (UNIQUE), `(student_id, lesson_id)` (UNIQUE) | `student_id`, `lesson_id`, `status`, `completion_percent`, `last_accessed_at`, `created_at`, `updated_at` | `idx_learning_progress_student_status`, `idx_learning_progress_insights` |
| `quiz_attempts` | `id`, `sync_event_id` (UNIQUE) | `student_id`, `lesson_id`, `score`, `total_questions`, `attempted_at`, `created_at`, `updated_at` | `idx_quiz_attempts_student_lesson`, `idx_quiz_attempts_student_attempted` |
| `quiz_responses` | `id`, `(attempt_id, question_id)` (UNIQUE) | `attempt_id`, `question_id`, `is_correct`, `created_at` (Note: `correct_option` lives on `quiz_questions` and must NOT be leaked in learner evidence) | `idx_quiz_responses_attempt_id`, `idx_quiz_responses_attempt_correct`, `idx_quiz_responses_question_correct` |
| `activity_events` | `id`, `event_id` (UNIQUE) | `student_id`, `event_type`, `entity_type`, `entity_id`, `payload_json`, `client_timestamp`, `sync_status`, `lifecycle_state`, `processing_attempts` | `idx_activity_events_student_sync`, `idx_activity_events_client_ts`, `idx_activity_events_student_ts`, `idx_activity_events_lifecycle` |
| `study_sessions` | `id` | `student_id`, `plan_id`, `lesson_id`, `subject_or_topic`, `scheduled_date`, `start_time`, `planned_duration_minutes`, `status`, `completed_at`, `actual_study_minutes`, `updated_at` | `idx_study_sessions_student_date`, `idx_study_sessions_plan_status` |
| `learning_goal_milestones` | `id` | `goal_id`, `student_id`, `title`, `target_value`, `current_value`, `is_completed`, `completed_at`, `updated_at` | `idx_goal_milestones_goal` |
| `notes` | `id`, `sync_event_id` (UNIQUE) | `student_id`, `lesson_id`, `title`, `body`, `language`, `created_at`, `updated_at` | `idx_notes_student_lesson`, `idx_notes_student_updated` |
| Recommendations | Computed on demand via `services/recommendation_service.py` (`generate_student_recommendations`) | Topic/lesson weakness & revision recommendations derived from progress + quiz history | Uses existing progress & quiz attempt indexes |

Note: No `examination_attempts` or `student_confidence_ratings` tables exist in `backend/database.py`. The Unified Learner Evidence Service must integrate the **actual existing tables** above without inventing non-existent tables or duplicating records.

## 3. Existing Services & Gaps Identified
- **Already Complete (Preserve, Do Not Duplicate):**
  - `services/learning_insights_service.py` (overview, trends, topic performance, cohort overview)
  - `services/learning_risk_service.py` (risk classification)
  - `services/recommendation_service.py` (adaptive recommendations)
  - `services/study_planner.py` & `services/learning_goals_service.py`
  - `services/sync_reliability.py` & `services/sync_batch_service.py`
  - `services/authorization.py` (`@require_auth`, `resolve_authorized_student_id`, `has_valid_internal_service_key`)
- **Genuine Round 7 Gap:**
  - There is no unified, cross-source **Learner Evidence** aggregation & query layer that normalizes `learning_progress`, `quiz_attempts` (plus response accuracy metadata without exposing `correct_option`), `activity_events`, `study_sessions`, `learning_goal_milestones`, `notes`, and active `recommendations` into a single traceable, filterable, paginated evidence stream and summary for frontend dashboards, AI context consumers, and analytics.

## 4. Contract & Registry Constraints
- `tests/test_api_registry.py` asserts exact equality between Flask `url_map` routes and `expected_paths`.
- `flask --app app:create_app api-contract-check` validates `docs/round5/backend/openapi.json` against registered Flask routes and `docs/round5/backend/openapi.baseline.json` (`0` breaking changes allowed).
- Therefore, all new `/api/v1/students/<student_id>/evidence*` routes must be registered in `backend/routes/__init__.py`, documented in `docs/round5/backend/openapi.json`, and added to `tests/test_api_registry.py`.
