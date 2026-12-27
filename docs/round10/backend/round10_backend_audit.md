# VidyaSetu Round 10 Backend Audit

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Repository:** `E:\vidyasetu-saicharan`  
**Round:** 10 — Unified Learning Journey Management Infrastructure

---

## 1. Existing Architecture & Baseline State

- **Git Baseline:** `HEAD` at `061d841 test(round9): fix query-plan detail extraction in validator test`, working tree clean.
- **Test Baseline:** `176 passed` across `backend/tests/` (`flask --app app:create_app api-contract-check` reports `133` registered and `133` documented OpenAPI operations with `0` breaking changes).
- **Database Schema:** `43` SQLite tables defined in `backend/database.py`, verified against `REQUIRED_TABLES` in `backend/services/database_health.py` and `EXPECTED_TABLES` in `backend/tests/test_database.py`.

## 2. Reusable Existing Components

| Component | Location | Reuse in Round 10 |
|---|---|---|
| Learner Evidence Service | `backend/services/learner_evidence_service.py` | Provides `query_learner_evidence`, `get_learner_evidence_summary`, `get_learner_evidence_history`, and `get_learner_evidence_by_topic` for orchestrator learner-state retrieval without duplicating queries or tables. |
| Study Goals Service | `backend/services/learning_goals_service.py` | Existing `study_goals`, `learning_goal_milestones`, and `learning_goal_history` handle goal milestones; Round 10 adds multi-goal priority/target tracking (`learning_goals`) and links `learning_journeys` to goals. |
| Authorization & Internal Auth | `backend/services/authorization.py` | `require_auth`, `resolve_authorized_student_id`, and `has_valid_internal_service_key` (`X-Internal-Service-Key`) provide student/admin and AI-orchestrator access control. |
| Validation & Error Responses | `backend/services/validation.py` | `error_response`, `parse_json_body`, and `require_non_empty_str` enforce uniform JSON validation and error payloads. |
| Route Registry & OpenAPI | `backend/routes/__init__.py`, `docs/round5/backend/openapi.json`, `backend/tests/test_api_registry.py` | Enforces 1:1 parity between registered Flask routes and OpenAPI documentation. |

## 3. Identified Round 10 Gaps

1. **No Unified Learning Journey Persistence:** Existing tables track standalone `study_goals`, `study_plans`, `assessments`, and `activity_events`, but there is no unified `learning_journeys` entity linking a student, optional goal, lifecycle state (`CREATED`/`ACTIVE`/`PAUSED`/`COMPLETED`/`CANCELLED`), optimistic concurrency `version`, and idempotency key.
2. **No Ordered Multi-Modal Activity Sequence:** There is no ordered `learning_journey_activities` table supporting all 11 journey activity types (`lesson_reading`, `simplified_explanation`, `telugu_explanation`, `audio_explanation`, `visual_diagram`, `interactive_activity`, `practice_quiz`, `revision_session`, `formal_assessment`, `ai_tutor_session`, `offline_package_study`) with `UNIQUE (journey_id, sequence_number)` and `activity_event_id` idempotency.
3. **No Journey Lifecycle History:** No append-only `learning_journey_history` table exists for auditing state transitions and supporting reliable journey resumption.
4. **No AI Decision & Intervention Outcome Persistence:** No `ai_decision_records` or `learning_interventions` tables exist to store Satya's AI orchestrator decisions (`selected_action`, `selected_ai_module`, `rationale_summary`, `evidence_refs_json`) and evaluate intervention outcomes across starting and subsequent assessments.
5. **No Consolidated Learner-State Endpoint for Orchestrator:** No single `/api/v1/students/<student_id>/learner-state` endpoint aggregates learner evidence, active goals, active journeys, and recent interventions.

## 4. Strict Role Boundaries

- **Backend Only:** All Round 10 work stays in `backend/` and `docs/round10/backend/`.
- **No AI Logic:** Satya owns AI mastery estimation, prioritisation, and next-best-action algorithms; backend persists and validates AI-supplied decisions and priorities.
- **No Frontend Logic:** Nihitha owns React/IndexedDB UI; backend exposes clean REST APIs and idempotent offline-safe endpoints.
