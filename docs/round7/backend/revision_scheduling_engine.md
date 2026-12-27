# Configurable Revision Scheduling Engine (`Round 7`)

**Module:** `backend/services/revision_scheduler_service.py`

## Capabilities
- **Configurable Intervals:** Defaults to `(1, 3, 7, 14)` days, overridable per call via `intervals_days`. Maximum scheduling horizon: `180` days.
- **Duplicate Active Prevention:** Enforces a partial unique index `idx_revision_schedule_student_topic_active` on `(student_id, topic_key)` where `status = 'scheduled'`.
- **Lifecycle:** `scheduled` -> `completed` (preserves UTC `completed_at` and optionally schedules `interval_step + 1`), `skipped`, `missed`, or `cancelled`.
- **Deterministic Plan Generator (`services/study_plan_generator.py`):** Builds previewable (`save=False`) or persisted (`save=True`) study + revision schedules within daily study limits, flagging capacity conflicts (`fits_deadline=False`).
- **Planning Analytics (`services/study_plan_analytics_service.py`):** Summarizes goals, plans, planned vs actual study minutes, overdue tasks/revisions, and topic revision frequency, distinguishing `no_available_data`, `zero_recorded_activity`, and `active`.
