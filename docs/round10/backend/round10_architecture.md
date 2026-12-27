# Round 10 Backend Architecture: Unified Learning Journey Management

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`

## Overview

Round 10 connects student learning records, AI-generated learning journeys from Satya's AI Learning Journey Orchestrator, ordered multi-modal learning activities, progress tracking, optimistic concurrency resumption, and intervention outcome evaluation.

## Layer Responsibilities

1. **Database Layer (`backend/database.py`):**
   - `learning_goals` — Student multi-goal management with AI-supplied `priority`, `status`, and `target_info_json`.
   - `learning_journeys` — Journey lifecycle (`CREATED`, `ACTIVE`, `PAUSED`, `COMPLETED`, `CANCELLED`), `version` for optimistic concurrency, and `idempotency_key`.
   - `learning_journey_activities` — Ordered activities (`UNIQUE (journey_id, sequence_number)`) across all 11 supported `ACTIVITY_TYPES` with `activity_event_id` deduplication.
   - `learning_journey_history` — Append-only lifecycle & version audit trail.
   - `ai_decision_records` — Persisted orchestrator decision rationale, selected AI module, and evidence references.
   - `learning_interventions` — Intervention lifecycle and outcome evaluation linking starting and subsequent assessments.

2. **Service Layer (`backend/services/`):**
   - `learning_journey_service.py` — Goal CRUD, journey lifecycle transitions, optimistic concurrency (`409 Conflict` on stale `expected_version`), idempotent creation/activity execution, and journey history.
   - `ai_decision_intervention_service.py` — AI decision recording, intervention tracking, and consolidated `get_orchestrator_learner_state` delegating evidence queries to `learner_evidence_service.py`.

3. **API Layer (`backend/routes/learning_journeys.py`):**
   - Supports both student/admin Bearer JWT authentication and `X-Internal-Service-Key` for Satya's AI orchestrator.
