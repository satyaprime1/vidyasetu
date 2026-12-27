# Round 10 Unified Learning Journey API Contract

All endpoints support `Authorization: Bearer <token>` (student/admin) or `X-Internal-Service-Key` (AI orchestrator).

## Multi-Goal Management
- `POST /api/v1/students/<student_id>/learning-goals` — Create a learning goal (`title`, `subject`, `priority`, `status`, `target_date`, `target_info`).
- `GET /api/v1/students/<student_id>/learning-goals` — List goals ordered by `priority ASC, id DESC` (optional `?status=`).
- `PATCH /api/v1/learning-goals/<goal_id>` — Update goal fields.

## Learning Journeys & Lifecycle
- `POST /api/v1/students/<student_id>/journeys` — Create journey with optional `idempotency_key` and initial ordered `activities`.
- `GET /api/v1/students/<student_id>/journeys` — List student journeys with `activity_summary` counts.
- `GET /api/v1/journeys/<journey_id>` — Retrieve journey details with ordered `activities`.
- `PATCH /api/v1/journeys/<journey_id>` — Update journey metadata/title with optional `expected_version` (`409` on mismatch).
- `POST /api/v1/journeys/<journey_id>/pause` — Transition `CREATED`/`ACTIVE` -> `PAUSED`.
- `POST /api/v1/journeys/<journey_id>/resume` — Transition `CREATED`/`PAUSED` -> `ACTIVE`.
- `POST /api/v1/journeys/<journey_id>/complete` — Transition to `COMPLETED` and stamp `completed_at`.
- `POST /api/v1/journeys/<journey_id>/cancel` — Transition to `CANCELLED`.
- `GET /api/v1/journeys/<journey_id>/history` — Retrieve append-only lifecycle & version history.

## Ordered Journey Activities
Supported `activity_type` values: `lesson_reading`, `simplified_explanation`, `telugu_explanation`, `audio_explanation`, `visual_diagram`, `interactive_activity`, `practice_quiz`, `revision_session`, `formal_assessment`, `ai_tutor_session`, `offline_package_study`.

- `POST /api/v1/journeys/<journey_id>/activities` — Append or insert an ordered activity (`sequence_number`, `activity_event_id`).
- `GET /api/v1/journeys/<journey_id>/activities` — List activities ordered by `sequence_number ASC`.
- `POST /api/v1/journey-activities/<activity_id>/start` — Start activity (transitions `CREATED` journey -> `ACTIVE`, idempotent on `activity_event_id`).
- `POST /api/v1/journey-activities/<activity_id>/complete` — Complete activity with `outcome` JSON (idempotent on `activity_event_id`).
- `POST /api/v1/journey-activities/<activity_id>/skip` — Skip pending/active activity with optional `reason`.

## AI Decisions, Interventions & Learner State
- `POST /api/v1/students/<student_id>/ai-decisions` — Record AI orchestrator decision (`decision_id` idempotent).
- `GET /api/v1/students/<student_id>/ai-decisions` — List recorded AI decisions (optional `?journey_id=`).
- `POST /api/v1/students/<student_id>/interventions` — Create intervention (`intervention_id` idempotent).
- `GET /api/v1/students/<student_id>/interventions` — List interventions (optional `?status=`).
- `PATCH /api/v1/interventions/<intervention_id>` — Update intervention `status`, `outcome_status`, `subsequent_assessment_id`, `outcome_metrics`.
- `GET /api/v1/students/<student_id>/learner-state` — Consolidated learner-state snapshot for Satya's AI orchestrator.
