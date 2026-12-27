# VidyaSetu Round 10 Implementation Plan

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Feature:** Unified Learning Journey Management Infrastructure

---

## 1. Database Schema Additions (`backend/database.py`)

Add 5 new SQLite tables with foreign keys, uniqueness constraints, and query indexes, and register them in `REQUIRED_TABLES` (`backend/services/database_health.py`) and `EXPECTED_TABLES` (`backend/tests/test_database.py`):

1. **`learning_goals`**: Multi-goal management per student with AI-supplied `priority`, `status` (`active`, `paused`, `completed`, `cancelled`), `target_info_json`, `goal_code`, `title`, `subject`, `target_date`.
2. **`learning_journeys`**: Unified journey record with `journey_code` (`UNIQUE`), `student_id`, optional `goal_id`, `title`, `description`, `status` (`CREATED`, `ACTIVE`, `PAUSED`, `COMPLETED`, `CANCELLED`), `version` (optimistic concurrency starting at `1`), `idempotency_key` (`UNIQUE`), `metadata_json`, `completed_at`.
3. **`learning_journey_activities`**: Ordered activities linked to `journey_id` with `UNIQUE (journey_id, sequence_number)`, `activity_type` validated against the 11 supported types, optional `lesson_id` and `assessment_id`, `status` (`pending`, `active`, `completed`, `skipped`, `cancelled`), `activity_event_id` (`UNIQUE` for offline sync idempotency), `started_at`, `completed_at`, `outcome_json`.
4. **`learning_journey_history`**: Append-only lifecycle and version audit log (`journey_id`, `student_id`, `version`, `event_type`, `previous_status`, `new_status`, `actor_type`, `details_json`, `created_at`).
5. **`ai_decision_records`**: Persisted orchestrator decision metadata (`decision_id` `UNIQUE`, `student_id`, `journey_id`, `activity_id`, `selected_action`, `selected_ai_module`, `rationale_summary`, `evidence_refs_json`, `execution_status`, `decided_at`).
6. **`learning_interventions`**: Intervention outcome tracking (`intervention_id` `UNIQUE`, `student_id`, `journey_id`, `activity_id`, `starting_assessment_id`, `subsequent_assessment_id`, `status`, `outcome_status`, `outcome_metrics_json`, `completed_at`).

*(Note: 6 tables total if `learning_goals` is included alongside the 5 journey/decision/intervention tables.)*

## 2. Service Layer (`backend/services/`)

1. **`backend/services/learning_journey_service.py`**:
   - Multi-goal CRUD (`create_learning_goal_v2`, `list_learning_goals_v2`, `update_learning_goal_v2`).
   - Journey CRUD & lifecycle (`create_journey`, `list_student_journeys`, `get_journey_detail`, `update_journey`, `pause_journey`, `resume_journey`, `complete_journey`, `cancel_journey`, `get_journey_history`).
   - Optimistic concurrency enforcement (`expected_version` mismatch returns `409 Conflict`).
   - Idempotent creation via `idempotency_key`.
   - Ordered activity management (`add_journey_activity`, `list_journey_activities`, `start_journey_activity`, `complete_journey_activity`, `skip_journey_activity`) supporting all 11 `ACTIVITY_TYPES` and `activity_event_id` deduplication.
2. **`backend/services/ai_decision_intervention_service.py`**:
   - AI decision persistence & query (`record_ai_decision`, `list_student_ai_decisions`).
   - Intervention lifecycle & outcome evaluation (`create_learning_intervention`, `list_student_interventions`, `update_learning_intervention`).
   - Orchestrator learner-state aggregation (`get_orchestrator_learner_state`) reusing `learner_evidence_service.py`.

## 3. REST API Layer (`backend/routes/learning_journeys.py`)

Expose authenticated endpoints supporting both student/admin Bearer tokens and `X-Internal-Service-Key` for Satya's orchestrator:
- Goals: `POST`/`GET /api/v1/students/<student_id>/learning-goals`, `PATCH /api/v1/learning-goals/<int:goal_id>`
- Journeys: `POST`/`GET /api/v1/students/<student_id>/journeys`, `GET`/`PATCH /api/v1/journeys/<int:journey_id>`, `POST /api/v1/journeys/<int:journey_id>/pause|resume|complete|cancel`, `GET /api/v1/journeys/<int:journey_id>/history`
- Activities: `POST`/`GET /api/v1/journeys/<int:journey_id>/activities`, `POST /api/v1/journey-activities/<int:activity_id>/start|complete|skip`
- AI Decisions & Interventions: `POST`/`GET /api/v1/students/<student_id>/ai-decisions`, `POST`/`GET /api/v1/students/<student_id>/interventions`, `PATCH /api/v1/interventions/<int:intervention_id>`
- Learner State: `GET /api/v1/students/<student_id>/learner-state`

Register `learning_journeys_bp` in `backend/routes/__init__.py` and update `docs/round5/backend/openapi.json` and `backend/tests/test_api_registry.py`.

## 4. Testing, Benchmarking & Documentation

- Add `backend/tests/test_round10_learning_journeys.py` covering goals, journey lifecycle, optimistic concurrency `409`, idempotent creation, all 11 activity types, `activity_event_id` deduplication, AI decisions, interventions, learner-state endpoint, and auth/ownership checks.
- Add `backend/benchmarks/benchmark_round10_journeys.py` measuring journey creation, activity listing, and learner-state retrieval latency.
- Run `py_compile`, `flask api-contract-check`, `pytest tests/test_round10_learning_journeys.py`, benchmark, and full `pytest tests -q`.
- Generate Round 10 documentation under `docs/round10/backend/` and update `backend/README.md` and `backend/API_CONTRACT.md`.
- Create clean local commits on `saicharan` without pushing.
