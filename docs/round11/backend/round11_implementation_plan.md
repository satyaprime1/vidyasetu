# VidyaSetu Round 11 Implementation Plan

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Scope:** Unified Learning Evidence, Competency & Skill Passport, Collaborative Learning, Peer Teaching, Socratic Discussion, and AI Data Integration Contracts

---

## Phase 1 — Database Schema Extensions (`backend/database.py`)

Add 11 normalized SQLite tables with foreign keys, uniqueness constraints, and composite indexes:
1. `competency_evidence` (provenance-tracked competency evidence with `UNIQUE(student_id, competency_code, source_module, source_record_id)`)
2. `skill_passports` (student passport header with `version`)
3. `skill_passport_entries` (claims with `claim_type` and `verification_status` separation)
4. `skill_passport_history` (append-only passport version audit log)
5. `learning_groups` (collaborative study groups)
6. `learning_group_members` (`UNIQUE(group_id, student_id)`, role & status)
7. `learning_group_history` (membership & role audit log)
8. `peer_teaching_sessions` (teacher/learner/group/lesson/status/feedback/evidence + `idempotency_key`)
9. `socratic_discussions` (group/lesson/topic/question + status & moderation)
10. `socratic_discussion_participants` (`UNIQUE(discussion_id, student_id)`)
11. `socratic_discussion_messages` (moderated messages + `idempotency_key`)

Update `REQUIRED_TABLES` in `backend/services/database_health.py` and `EXPECTED_TABLES` in `backend/tests/test_database.py`.

## Phase 2 — Unified Learning Evidence Extension (`backend/services/learner_evidence_service.py`)

- Add adapters for existing and Round 11 evidence sources:
  - `assessment_attempt` (`assessment_attempts` joined with `assessments`)
  - `multimodal_activity` (`multimodal_activities`)
  - `journey_activity` (`learning_journey_activities`)
  - `peer_teaching` (`peer_teaching_sessions`)
  - `socratic_discussion` (`socratic_discussion_messages`)
  - `competency_evidence` (`competency_evidence`)
- Standardize `source_record_id`, `verification_status`, `provenance`, and optional `project_id`/`milestone_id` metadata without duplicating source tables.

## Phase 3 — Competency Intelligence & Skill Passport Services

- `backend/services/competency_passport_service.py`:
  - Record and query `competency_evidence` with duplicate prevention and provenance validation.
  - Retrieve/create/update `skill_passports` and `skill_passport_entries`, enforcing that `ai_inferred_competency` cannot be marked `verified` without an authorised verification step, and recording `skill_passport_history`.
  - Provide curriculum-evidence & learning-pattern data retrieval helpers reusing `lessons`, `learner_evidence_service.py`, and `competency_evidence`.

## Phase 4 — Collaborative Learning, Peer Teaching & Socratic Discussion Services

- `backend/services/collaboration_service.py`:
  - Learning group CRUD, membership management, role updates, and membership history with strict group-member/owner authorization.
  - Peer teaching session creation, participant validation, status transitions, completion, and participation history.
  - Socratic discussion creation, participant management, message persistence with validation, moderation/flagging, and safe closure.

## Phase 5 — REST APIs, Contract Parity, Tests & Documentation

- Add `backend/routes/competency_passport.py` and `backend/routes/collaboration.py`; register both in `backend/routes/__init__.py`.
- Update `docs/round5/backend/openapi.json` and `backend/tests/test_api_registry.py`.
- Add comprehensive tests in `backend/tests/test_round11_evidence_and_collaboration.py` and benchmark in `backend/benchmarks/benchmark_round11_evidence_collaboration.py`.
- Write Round 11 documentation suite in `docs/round11/backend/`, run `api-contract-check`, targeted tests, benchmark, and full regression suite, then create clean local commits on `saicharan`.
