# Round 4 Durable Offline Synchronization Engine

**Modules:** `backend/services/event_lifecycle.py`, `backend/services/sync_reliability.py`, `backend/routes/sync.py`

## Event Lifecycle State Machine
Valid states: `pending`, `processing`, `processed`, `duplicate`, `retryable`, `rejected`, `conflict`.

Allowed transitions (`ALLOWED_TRANSITIONS`):
- `pending` -> `processing`, `rejected`, `conflict`, `duplicate`
- `processing` -> `processed`, `duplicate`, `retryable`, `rejected`, `conflict`
- `retryable` -> `processing`, `processed`, `rejected`, `conflict`
- `processed` -> `duplicate`, `conflict`
- `duplicate` -> `duplicate`
- `rejected` -> `rejected`
- `conflict` -> `conflict`

## Idempotency, Bounded Retries & Conflict Rules
1. **Same `student_id` + `event_id` + identical `payload_hash`**: Marked `duplicate` (`already_processed: true`), never applied twice.
2. **Same `event_id` + different `payload_hash` (or different `student_id`)**: Marked `conflict` (`preserved_server_state`).
3. **Stale `client_timestamp` on `learning_progress`**: Preserves newer server progress and marks `sync_status='conflict'`, `lifecycle_state='conflict'`.
4. **Transient SQLite `OperationalError`**: `upsert_retryable_event` increments `processing_attempts` and sets `lifecycle_state='retryable'` until `MAX_SYNC_EVENT_RETRIES` (default `3`), after which it transitions permanently to `rejected` (`MAX_RETRIES_EXCEEDED`).
5. **Status Inspection**: `GET /api/sync/events/<event_id>?student_id=<id>` returns persistent lifecycle metadata (enforcing `403` on cross-student lookup).
