# Round 6 API Changes (Non-Breaking Minor Additions)

All 54 existing Round 1–5 operations remain unchanged (`breaking_count == 0`). Four new operations were added and registered in `docs/round5/backend/openapi.json`:
1. `GET /api/health/ready` — Public liveness + dependency status (`?details=true` requires `admin`).
2. `GET /api/sync/conflicts` — `@require_auth()`, paginated unresolved conflict events for the authenticated student.
3. `POST /api/sync/conflicts/<event_id>/resolve` — `@require_auth()`, resolves a conflict (`keep_server`, `accept_client`, `dismiss`) and invalidates insights cache.
4. `GET /api/sync/retryable` — `@require_auth()`, paginated bounded retryable sync events for the authenticated student.
5. `GET /api/assistant/context/<student_id>` — Accessible to owning student, `admin`, or `X-Internal-Service-Key`.
6. `POST /api/sync` (extended backward-compatibly) — Optional `client_batch_id` for idempotent batch replay; returns `batch_id` and `idempotent_replay`.
7. `GET /api/sync/batches` — `@require_auth()`, paginated sync batch history with optional `status` filter.
8. `GET /api/sync/batches/<batch_id>` — `@require_auth()`, single sync batch detail with student ownership check (`403`).
9. `GET /api/sync/diagnostics` — `@require_auth(roles=["admin"])`, aggregate batch and event failure diagnostics.
