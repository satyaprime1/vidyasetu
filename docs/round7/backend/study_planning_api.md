# Study Planning & Revision APIs (`Round 7`)

Registered in `backend/routes/revision_planning.py` under `/api/v1/students` and validated in `docs/round5/backend/openapi.json` (`80` total operations):

1. `GET /api/v1/students/<student_id>/revision-schedule` — Query params: `bucket` (`all`, `upcoming`, `overdue`, `completed`, `skipped`, `missed`), `reference_date`, `page`, `limit`, `include_frequency`, `subject`.
2. `POST /api/v1/students/<student_id>/revision-sessions` — Schedule a revision (`lesson_id` or `topic`, optional `scheduled_date`, `interval_step`, `intervals_days`, `sync_event_id`).
3. `PATCH /api/v1/students/<student_id>/revision-sessions/<revision_id>` — Perform `action`: `complete`, `reschedule`, `skip`, `miss`, or `cancel`.
4. `POST /api/v1/students/<student_id>/study-plans/generate` — Preview (`save=false`) or persist (`save=true`) a deterministic study + revision plan.
5. `GET /api/v1/students/<student_id>/study-planning/analytics` — Deterministic goal, plan, session, and revision analytics.
