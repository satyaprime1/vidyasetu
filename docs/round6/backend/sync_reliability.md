# Round 6 Offline Synchronization Reliability

Extends the existing `POST /api/sync` durable lifecycle without replacing it:
- **Conflict Detection**: Repeated `event_id` with differing SHA-256 `payload_hash` is recorded with `sync_status='conflict'` and `lifecycle_state='conflict'`.
- **Manual-Review Queue (`GET /api/sync/conflicts`)**: Students can inspect unresolved conflicts paginated by `page` and `limit`.
- **Deterministic Resolution (`POST /api/sync/conflicts/<event_id>/resolve`)**: Supports `keep_server`, `accept_client`, and `dismiss`, appends an immutable `[resolved:<resolution>@<utc>]` audit note to `conflict_reason`, enforces student ownership (`403`), and invalidates cached insights.
- **Retryable Inspection (`GET /api/sync/retryable`)**: Lists bounded retryable sync events owned by the authenticated student.
- **Batch Tracking & Idempotent Replay (`sync_batch_service.py`, `GET /api/sync/batches*`, `GET /api/sync/diagnostics`)**: Persists every `POST /api/sync` run in `sync_batches`, supports safe `client_batch_id` replay, and exposes admin-only operational diagnostics.
