# Round 4 Backend Audit – VidyaSetu

**Auditor:** Boga Sai Charan (`@BSaicharan1`)  
**Repository:** `https://github.com/satyaprime1/vidyasetu` (`saicharan` branch)  
**Baseline Commit:** `7f04306`

---

## 1. Existing Capabilities (Rounds 1–3.2 Already Implemented)
- **Database Core (`backend/database.py`)**: SQLite WAL mode, `PRAGMA foreign_keys = ON`, `busy_timeout = 5000`, `PRAGMA cache_size = -16000`, `db_session` / `db_transaction` context managers, 10 tables, triggers (`lesson_change_log`), and composite indexes (`idx_learning_progress_insights`, `idx_quiz_attempts_student_attempted`, `idx_activity_events_student_ts`, `idx_notes_student_updated`, `idx_lessons_subject_nocase`, `idx_lessons_grade_nocase`, `idx_backup_history_student_created`).
- **Observability (`backend/services/observability.py`)**: `X-Request-ID` generation/sanitization and structured latency logging.
- **Rate Limiting & AI Resilience (`backend/services/rate_limiter.py`, `backend/services/ai_provider.py`, `backend/routes/assistant.py`)**: Sliding-window rate limiting (`429`), `CircuitBreaker`, `BoundedSemaphore`, transient `ConnectionError` retry, and `ThreadPoolExecutor` timeout (`504`).
- **Health Diagnostics (`backend/services/database_health.py`, `backend/routes/health.py`)**: Connectivity, schema readiness, and `PRAGMA quick_check(1)`.
- **Backup & Restore (`backend/services/backup_service.py`, `backend/services/restore_service.py`, `backend/cli/backup_cli.py`)**: Student-isolated SHA-256 checksummed export, dry-run, and atomic merge-restore via Flask CLI.

## 2. Missing Round 4 Requirements & Technical Weaknesses
1. **No Persistent Per-Event Sync Lifecycle**: `activity_events` only tracks `sync_status IN ('pending', 'synced', 'conflict')` and lacks `payload_hash`, `lifecycle_state`, `processing_attempts`, `received_at`, `last_attempt_at`, `processed_at`, and `last_error_code`.
2. **No Bounded Retry / Recovery State Machine**: `POST /api/sync` does not distinguish retryable failures from permanent rejections or enforce `MAX_SYNC_EVENT_RETRIES`, nor does it expose per-event `event_results` acknowledgements (`newly_processed`, `already_processed`, `retryable`).
3. **Cross-Student `event_id` Ownership Gap in `/api/sync`**: If Student B submits an `event_id` already owned by Student A, payload comparison occurs without explicitly flagging cross-student ownership violation.
4. **Error Response `request_id` Consistency**: `X-Request-ID` is present in response headers, but JSON error bodies from `error_response()` and `@application.errorhandler` do not include `request_id`.

## 3. Round 4 Implementation Plan
- **Modify**: `backend/config.py`, `backend/database.py`, `backend/services/validation.py`, `backend/app.py`, `backend/routes/sync.py`, `backend/API_CONTRACT.md`, `backend/README.md`.
- **Create**: `backend/services/event_lifecycle.py`, `backend/services/sync_reliability.py`, `backend/tests/test_round4_sync_reliability.py`, `backend/tests/test_round4_database_integrity.py`, `backend/tests/test_round4_api_reliability.py`, `backend/tests/benchmark_round4.py`, and the 8 `docs/round4/` documents.
- **Integration Dependencies**: Preserves all existing Round 1–3.2 contracts for Nihitha (Frontend) and Sai Harshini (AI).
