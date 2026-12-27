# VidyaSetu Study Planner & Learning Goal Management Audit (5.1)

## 1. Existing Capabilities Reused
- **Authentication & Ownership**: `services/authorization.py` (`require_auth`, `resolve_authorized_student_id`, `is_auth_required`).
- **Lessons & Progress**: `lessons`, `learning_progress` (`status='completed'`, `last_accessed_at`, `updated_at`), `quiz_attempts`, `activity_events` (deduplicated by `event_id`).
- **Adaptive Recommendations**: `services/recommendation_service.py` (`generate_student_recommendations`).
- **Validation & DB**: `services/validation.py` (`error_response`, `parse_json_body`, `parse_positive_int`, `require_non_empty_str`, `is_valid_iso_timestamp`) and `database.py` (`db_session`, `db_transaction`).
- **Contract Guardian**: `docs/round5/backend/openapi.json` and `flask api-contract-check` (new Study Planner routes will be added as non-breaking `minor` endpoints).

## 2. Missing Capabilities
- No `study_plans`, `study_goals`, or `study_sessions` tables exist in SQLite.
- No study plan lifecycle (`active`, `completed`, `paused`, `archived`), daily/weekly goal definitions, scheduled session management, session execution (`start`, `pause`, `resume`, `complete`), upcoming/overdue session queries, or streak/adherence analytics exist.

## 3. Implementation Plan
1. Add `study_plans`, `study_goals`, and `study_sessions` tables with composite indexes in `backend/database.py` and register them in `services/database_health.py` and `tests/test_database.py`.
2. Implement `backend/services/study_planner.py` (plans, goals, sessions, overlap detection, session lifecycle, upcoming/overdue/reminder views).
3. Implement `backend/services/study_analytics.py` (daily/weekly goal completion, deduplicated streaks, adherence, subject-wise scheduled vs completed, adaptive plan adjustment signals via `generate_student_recommendations`).
4. Implement `backend/routes/study_plans.py`, register `study_plans_bp` in `routes/__init__.py`, and update `docs/round5/backend/openapi.json` + `tests/test_api_registry.py`.
5. Add automated tests (`test_study_plans.py`, `test_study_sessions.py`, `test_study_analytics.py`) and documentation (`study_planner_frontend_integration.md`, `study_planner_implementation.md`, `README.md`, `API_CONTRACT.md`).
