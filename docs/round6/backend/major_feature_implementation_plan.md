# Round 6 Major Feature Implementation Plan: Sync Batch Tracking, Idempotent Batch Replay & Operational Diagnostics

## 1. Existing Gap
While `POST /api/sync` (`1137b47`, `6eaeca8`) tracks per-event lifecycle states (`processed`, `retryable`, `conflict`, `rejected`), batch-level synchronization runs were ephemeral with no `sync_batches` table, no `client_batch_id` replay protection, no student batch history endpoint, and no admin operational sync diagnostics.

## 2. Solution Implemented
- **Database (`backend/database.py`)**: `sync_batches` table with `UNIQUE(batch_id)`, `idx_sync_batches_student_created`, and partial unique index `idx_sync_batches_client_id` on `(student_id, client_batch_id) WHERE client_batch_id IS NOT NULL`.
- **Service (`backend/services/sync_batch_service.py`)**: `find_cached_batch_by_client_id`, `record_sync_batch`, `list_student_sync_batches`, `get_sync_batch_detail`, `get_sync_operational_diagnostics`.
- **API (`backend/routes/sync.py`, `docs/round5/backend/openapi.json`)**:
  - Backward-compatible `client_batch_id` + `batch_id` + `idempotent_replay` in `POST /api/sync`.
  - `GET /api/sync/batches`, `GET /api/sync/batches/<batch_id>`, and `GET /api/sync/diagnostics` (`admin` only).
- **Tests & Benchmarks**: `backend/tests/test_round6_sync_batches.py` and `backend/benchmarks/benchmark_round6_sync_batches.py`.
