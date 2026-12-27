# Study Planning Offline Sync & Conflict Rules (`Round 7`)

- **Idempotency:** `schedule_revision` accepts `sync_event_id` (UNIQUE column) and returns the existing record with `idempotent_replay: true` (`200 OK`) when replayed for the same student.
- **Completed History Protection:** `reschedule_revision` and `update_revision_status` reject modifications to already `completed` revisions with `409 Conflict` (`completed_revision_conflict`), preventing stale offline updates from overwriting completed work.
- **Duplicate Prevention:** Active revisions for the same `(student_id, topic_key)` are rejected with `409 Conflict` (`duplicate_active_revision`).
