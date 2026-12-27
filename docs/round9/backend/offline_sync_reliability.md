# Round 9 Offline & Sync Reliability

- `record_integration_event` enforces idempotency on `event_id` (`200` on replay with `idempotent_replay: true`).
- `preview_student_data_governance` counts only `synced` `activity_events` and `read` `notifications`, never touching `pending` or `conflict` offline records or completed assessments.
