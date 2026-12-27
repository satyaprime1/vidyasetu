# VidyaSetu Round 7 Backend Implementation Plan

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Feature:** Unified Learner Evidence Service (`Round 7`)  

## 1. Architecture & Scope
Implement a read-only, non-duplicative **Unified Learner Evidence Service** that aggregates and normalizes existing SQLite learning records into a consistent evidence model with full source traceability (`source_table`, `source_id`, `sync_event_id`) and zero schema duplication.

### Evidence Types Supported
1. `lesson_progress` (from `learning_progress` joined with `lessons`)
2. `quiz_attempt` (from `quiz_attempts` joined with `lessons` and aggregated `quiz_responses` counts — **never** exposing `correct_option` or answer keys)
3. `activity_event` (from `activity_events` joined with `lessons` when `entity_type = 'lesson'`)
4. `study_session` (from `study_sessions` joined with `lessons`)
5. `goal_milestone` (from `learning_goal_milestones` joined with `study_goals`)
6. `student_note` (from `notes` joined with `lessons`)
7. `recommendation_signal` (from `generate_student_recommendations` when requested/included)

## 2. Files to Create / Modify
- **New Service:** `backend/services/learner_evidence_service.py`
  - Query, filter (`evidence_type`, `subject`, `lesson_id`, `source_table`, `start_date`, `end_date`), deduplicate/trace, sort chronologically (`DESC` / `ASC`), and paginate unified learner evidence.
  - Provide structured aggregations: `get_learner_evidence_summary`, `get_learner_evidence_history`, `get_learner_evidence_by_topic`, `list_supported_evidence_types`.
- **New Route Blueprint:** `backend/routes/learner_evidence.py`
  - `GET /api/v1/students/<student_id>/evidence`
  - `GET /api/v1/students/<student_id>/evidence/summary`
  - `GET /api/v1/students/<student_id>/evidence/history`
  - `GET /api/v1/students/<student_id>/evidence/topics`
  - `GET /api/v1/students/<student_id>/evidence/types`
  - Protected by Bearer auth (`@require_auth()` + `resolve_authorized_student_id`) OR valid `X-Internal-Service-Key` for AI/internal consumers.
- **Modified Wiring & Contracts:**
  - `backend/routes/__init__.py` (register `learner_evidence_bp`)
  - `docs/round5/backend/openapi.json` (add the 5 new `/api/v1/students/{student_id}/evidence*` operations)
  - `backend/tests/test_api_registry.py` (add the 5 new paths to `expected_paths`)
- **New Tests & Benchmark:**
  - `backend/tests/test_learner_evidence.py`
  - `backend/tests/test_learner_evidence_api.py`
  - `backend/benchmarks/benchmark_learner_evidence.py` (100 / 1,000 / 10,000 records)
- **Round 7 Documentation Suite:**
  - `docs/round7/backend/*` + updates to `backend/README.md` and `backend/API_CONTRACT.md`.

## 3. Verification Plan
1. `python -m py_compile` on all new/modified Python files.
2. `flask --app app:create_app api-contract-check` (`valid: true`, `0` breaking changes).
3. `pytest tests/test_learner_evidence.py tests/test_learner_evidence_api.py -v` and full `pytest tests -v`.
4. Run `benchmarks/benchmark_learner_evidence.py` and record measured timings.
5. `git diff --check` and review `git status --short` (do not commit or push).
