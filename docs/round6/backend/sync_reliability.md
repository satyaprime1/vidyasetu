# Round 6 Offline Synchronization Reliability

Extends the existing `POST /api/sync` durable lifecycle without replacing it:
- **Conflict Detection**: Repeated `event_id` with differing SHA-256 `payload_hash` is recorded with `sync_status='conflict'` and `lifecycle_state='conflict'`.
- **Manual-Review Queue (`GET /api/sync/conflicts`)**: Students can inspect unresolved conflicts paginated by `page` and `limit`.
- **Deterministic Resolution (`POST /api/sync/conflicts/<event_id>/resolve`)**: Supports `keep_server`, `accept_client`, and `dismiss`, appends an immutable `[resolved:<resolution>@<utc>]` audit note to `conflict_reason`, enforces student ownership (`403`), and invalidates cached insights.
