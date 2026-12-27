# Round 6 Major Feature Plan: Sync Batch Tracking, Idempotent Batch Replay & Operational Diagnostics

## 1. Selected Problem & Audit Finding
While `POST /api/sync` (`1137b47`, `6eaeca8`) tracks per-event lifecycle states (`processed`, `retryable`, `conflict`, `rejected`), **batch-level synchronization runs are ephemeral**:
- No `sync_batches` table exists in SQLite.
- If a client's network connection drops after `POST /api/sync` commits but before the HTTP 200 response arrives, retrying with a `client_batch_id` cannot return a persisted batch summary.
- Students have no `GET /api/sync/batches` history, and administrators have no `GET /api/sync/diagnostics` operational view of failed, retryable, or conflicting sync operations.

## 2. Proposed Solution
1. **Schema (`database.py`)**: Add `sync_batches` with `UNIQUE(batch_id)`, partial unique index `idx_sync_batches_client_id` on `(student_id, client_batch_id) WHERE client_batch_id IS NOT NULL`, and `idx_sync_batches_student_created`.
2. **Service (`services/sync_batch_service.py`)**: Batch persistence, `client_batch_id` replay lookup, paginated student batch history, and admin diagnostics aggregation.
3. **Routes (`routes/sync.py`)**: Backward-compatible `client_batch_id` + `batch_id` on `POST /api/sync`, plus `GET /api/sync/batches`, `GET /api/sync/batches/<batch_id>`, and `GET /api/sync/diagnostics` (`admin` only).
