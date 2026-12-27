# Round 7 Sync Reliability Alignment

- `activity_events` records retain their `event_id`, `sync_status`, and `lifecycle_state` metadata in normalized `activity_event` evidence items.
- Domain tables (`learning_progress`, `quiz_attempts`, `notes`) preserve their `sync_event_id` field on normalized evidence items so offline-first sync diagnostics and client replay workflows can correlate synced records end-to-end.
- No changes were made to Round 6 `sync_batches` or `sync_reliability.py` behavior.
