# VidyaSetu Round 6 Implementation Plan

## Prioritized Improvements (Continuing from Round 5)
1. **API Reliability & Exception Standardization** (`app.py`, `services/observability.py`): Global `Exception` JSON handler with `request_id` and standard security headers (`nosniff`, `DENY`, `no-referrer`, `no-store` on sensitive routes).
2. **Health vs Dependency Readiness** (`routes/health.py`): Separate `/api/health/ready` endpoint distinguishing app liveness from SQLite + AI provider readiness.
3. **Offline Sync Conflict & Retryable Inspection** (`services/sync_reliability.py`, `routes/sync.py`):
   - `GET /api/sync/conflicts` & `POST /api/sync/conflicts/<event_id>/resolve` for manual-review conflict resolution.
   - `GET /api/sync/retryable` for inspecting bounded retryable sync events before client retry.
4. **AI Backend Integration Context** (`services/ai_context_service.py`, `routes/assistant.py`): `GET /api/assistant/context/<student_id>` for authorized AI context retrieval without modifying Sai Harshini's Gemini logic.
5. **Migration Safety & Verification** (`tests/test_round6_migration_and_perf.py`): Verify `init_db()` preserves existing student records on legacy databases, verify unhandled exception sanitization, and measure Round 6 endpoint latencies.
