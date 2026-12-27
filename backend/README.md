# VidyaSetu Backend (Round 1 + Round 2)

Python + Flask + SQLite REST API for **VidyaSetu – Offline-First AI Learning Companion** (Team HEXO ELITE).

## Directory Structure

```text
backend/
├── app.py                              # Flask initialization, CORS, blueprint registration, error handlers
├── config.py                           # Environment-based config (including REVISION_SCORE_THRESHOLD)
├── database.py                         # SQLite connection, DDL, additive migrations, init_db
├── requirements.txt                    # Python dependencies
├── routes/
│   ├── __init__.py                     # Blueprint registry (ALL_BLUEPRINTS)
│   ├── health.py                       # GET /api/health (Round 1)
│   ├── lessons.py                      # GET /api/lessons, GET /api/lessons/<id>
│   ├── progress.py                     # POST /api/progress
│   ├── quiz.py                         # POST /api/quiz/submit (server-side grading)
│   ├── sync.py                         # POST /api/sync (bulk + savepoint-isolated sync)
│   ├── lesson_sync.py                  # GET /api/sync/lessons/manifest & /changes
│   ├── insights.py                     # GET /api/insights
│   └── assistant.py                    # POST /api/assistant (AI provider interface)
├── services/
│   ├── __init__.py
│   ├── ai_provider.py                  # AssistantProvider interface for Sai Harshini's AI integration
│   ├── lesson_sync.py                  # Content hashing, manifest, & incremental sync service
│   └── validation.py                   # Reusable JSON/type validation and error helpers
├── tests/
│   ├── test_health.py                        # Round 1 health & 404 tests
│   ├── test_database.py                      # Schema, connectivity, and idempotency tests
│   ├── test_lessons_and_progress.py          # Lesson listing/detail & progress tests
│   ├── test_quiz_and_sync.py                 # Server quiz grading & batch sync tests
│   ├── test_insights_and_assistant.py        # Insights calculation & AI interface tests
│   ├── test_lesson_pagination.py             # Paginated lesson catalog & index tests
│   ├── test_lesson_sync.py                   # Content versioning & incremental sync tests
│   ├── test_sync_performance_and_concurrency.py # Batch limits, concurrency, WAL & sync tests
│   └── benchmark_lesson_sync.py              # Initial vs incremental lesson sync benchmark
├── benchmark_sync.py                         # Reproducible sync performance benchmark
├── API_CONTRACT.md                           # Detailed endpoint request/response contract
└── README.md                                 # Backend setup, optimizations, and benchmarks
```

## Setup & Startup

1. Navigate to `backend/`:
   ```bash
   cd backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Optional environment variables:
   - `FLASK_HOST` (default: `127.0.0.1`)
   - `FLASK_PORT` (default: `5000`)
   - `FLASK_DEBUG` (default: `false`)
   - `DATABASE_PATH` (default: `backend/vidyasetu.db`)
   - `REVISION_SCORE_THRESHOLD` (default: `60.0`)
   - `MAX_SYNC_BATCH_SIZE` (default: `1000`)
   - `SQLITE_TIMEOUT_SECONDS` (default: `30.0`)
   - `CORS_ORIGINS` (default: `http://localhost:5173,http://127.0.0.1:5173`)
4. Run the Flask server:
   ```bash
   python app.py
   ```
5. Run the full backend test suite:
   ```bash
   python -m unittest discover -s tests -v
   ```

## AI Provider Integration (for Sai Harshini)

To connect Gemini or another AI provider without modifying routes, implement `services.ai_provider.AssistantProvider` and register an instance via `services.ai_provider.register_assistant_provider(provider)` during app initialization.

## Performance Optimizations & SQLite Tuning

- **SQLite Connection & WAL Mode (`database.py`)**: Enables `PRAGMA journal_mode = WAL` for file-backed databases, `PRAGMA synchronous = NORMAL`, `PRAGMA busy_timeout = 5000`, `PRAGMA temp_store = MEMORY`, and a 30s connection timeout (`SQLITE_TIMEOUT_SECONDS`) to support concurrent readers/writers safely.
- **Indexes Added**:
  - `idx_learning_progress_insights` on `learning_progress (student_id, status, completion_percent)` — covering index for `/api/insights` completion counts and in-progress revision queries.
  - `idx_lessons_subject_nocase` on `lessons (LOWER(subject), LOWER(grade))` and `idx_lessons_grade_nocase` on `lessons (LOWER(grade))` — expression indexes for case-insensitive `/api/lessons` filtering.
- **Bulk Offline Sync (`routes/sync.py`)**:
  - Enforces `MAX_SYNC_BATCH_SIZE` (default `1000`, returning `413 Payload Too Large` when exceeded).
  - Pre-validates event shapes and intra-batch duplicates in memory before opening SQLite writes.
  - Bulk pre-fetches existing `event_id`s and referenced `lesson_id`s in chunked `IN` queries (`900` IDs per chunk).
  - Inserts new events and entity updates in a single transaction via `executemany`, with automatic per-event `SAVEPOINT` fallback on concurrent `sqlite3.IntegrityError`.
- **Insights Aggregation (`routes/insights.py`)**: Consolidates `total_lessons`, `completed_lessons`, `quiz_attempts`, and `average_quiz_score` into a single SQLite query.

## Sync Benchmark Methodology & Measured Results

Run `python benchmark_sync.py` (measures `time.perf_counter()`, SQLite trace operation counts, and `tracemalloc` peak memory on identical seeded SQLite databases):

| Batch Size | Baseline Time | Optimized Time | Baseline SQL Ops | Optimized SQL Ops | Baseline Dup Time | Optimized Dup Time | Optimized Dup SQL Ops |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 100 events | 717.91 ms | 76.75 ms | 601 | 208 | 20.90 ms | 11.35 ms | 6 |
| 500 events | 3325.01 ms | 137.52 ms | 3001 | 1008 | 65.13 ms | 18.39 ms | 6 |
| 1000 events | 6543.86 ms | 222.82 ms | 6001 | 2009 | 144.41 ms | 26.74 ms | 7 |

- **Round 6 Sync Batch Tracking, Diagnostics & AI Context (`services/sync_batch_service.py`, `services/ai_context_service.py`, `routes/sync.py`, `routes/assistant.py`, `routes/health.py`)**:
  - Persists `sync_batches` with optional `client_batch_id` idempotent replay, paginated `/api/sync/batches`, `/api/sync/conflicts*`, `/api/sync/retryable`, and admin-only `/api/sync/diagnostics`.
  - Adds `/api/health/ready`, global JSON `Exception` handling, security headers, and `/api/assistant/context/<student_id>`.

- **Learning Insights, Early-Warning & Reporting Engine (`services/learning_insights_service.py`, `services/learning_risk_service.py`, `services/learning_reports_service.py`, `routes/learning_insights.py`)**:
  - Computes student activity summaries, lesson completion rates, quiz/activity trends, topic strengths/weaknesses, 7-day period comparisons, and bounded TTL caching.
  - Classifies `Low`/`Medium`/`High` learning risk with configurable thresholds, evidence, timestamps, and small-dataset safeguards.
  - Provides student-scoped and admin-only cohort reports in JSON and formula-safe CSV.

- **Personalized Study Planner & Learning Goal Engine (`services/study_planner.py`, `services/study_analytics.py`, `routes/study_plans.py`)**:
  - Manages student-owned study plans (`active`, `paused`, `completed`, `archived`), daily/weekly learning goals, and non-overlapping scheduled study sessions (`start`, `pause`, `resume`, `complete`, reschedule).
  - Computes verified goal completion, study streaks, adherence, subject-wise progress, upcoming/overdue reminders, and adaptive adjustment signals from SQLite records.

- **API Integration Guardian 5.0 (`services/api_contract_service.py`, `services/api_compatibility.py`, `cli/contract_cli.py`, `docs/round5/backend/openapi.json`)**:
  - Machine-readable OpenAPI 3.1.0 contract covering all 25 paths / 29 HTTP operations, with mtime-cached parsing and `$ref` validation.
  - Detects route/method/parameter drift and semantic breaking changes against `docs/round5/backend/openapi.baseline.json`.
  - Protected CLI commands `flask api-contract-check` and `flask api-contract-report`, enforced in CI via `.github/workflows/backend-contract-check.yml`.

- **Student Identity, Authentication & Authorization Engine (`services/auth_service.py`, `services/token_service.py`, `services/authorization.py`, `services/auth_audit.py`, `routes/auth.py`, `routes/students.py`, `cli/auth_cli.py`)**:
  - One-time, expiring enrollment tokens (`flask auth-create-enrollment`), normalized usernames, Werkzeug PBKDF2-SHA256 password hashing, and temporary lockout + rate-limited login.
  - Cryptographically random Bearer access/refresh tokens stored strictly as SHA-256 hashes in `auth_sessions`, with atomic refresh-token rotation and token-family replay revocation.
  - Enforces student ownership across progress, quiz, recommendations, insights, notes, sync (including per-event batch checks), AI assistant, and authenticated student portability (`/api/students/me/export`, `/api/students/me/import/preview`, `/api/students/me/import`), plus RBAC (`admin` / `X-Internal-Service-Key` for `/api/quiz/generate` and `/api/health?details=true`).

- **Managed SQLite Backup Lifecycle & Disaster Recovery (`services/managed_backup_service.py`, `services/disaster_recovery_service.py`, `cli/disaster_recovery_cli.py`)**:
  - Creates consistent SQLite hot backups (`sqlite3.Connection.backup()`) into `MANAGED_BACKUP_DIR` under thread locking with SHA-256 checksums, `PRAGMA integrity_check(1)`, and metadata in `managed_backups`.
  - Enforces configurable retention (`BACKUP_RETENTION_MAX_COUNT`, `BACKUP_RETENTION_MAX_AGE_DAYS`) with dry-run preview, last-valid-backup protection, active-restore protection, and audit logging in `backup_retention_log`.
  - Verifies restore readiness (`verify_restore_readiness`), creates pre-restore snapshots, performs atomic confirmation-gated restores (`execute_disaster_restore`), and logs outcomes in `disaster_restore_log`.
  - Protected Flask CLI commands: `flask backup-create`, `flask backup-list`, `flask backup-verify`, `flask backup-retention`, `flask backup-restore-check`, `flask db-backup-restore`.

- **Cross-Device Student Data Portability (`services/student_data_export.py`, `services/student_data_import.py`, `cli/student_data_cli.py`)**:
  - Exports student-isolated learning records using natural keys (`lesson_code`, `sync_event_id`, `event_id`, `question_text`) so packages migrate across installations with differing auto-increment primary keys.
  - Excludes `correct_option` answer keys and enforces `MAX_PORTABILITY_EXPORT_BYTES` (10 MB default).
  - Prevents duplicate package imports via SQLite `UNIQUE(backup_id)` and `UNIQUE(student_id, package_checksum)` on `student_data_imports`, logging per-record mappings in `student_data_import_records`.
  - Exposed via protected Flask CLI (`flask student-export`, `flask student-import-preview`, `flask student-import [--apply]`).

- **Learning Data Integrity & Safe Recovery Engine (`services/data_integrity.py`, `services/data_recovery.py`, `cli/integrity_cli.py`)**:
  - Audits SQLite `PRAGMA integrity_check(1)`, `PRAGMA foreign_key_check`, required tables/columns, orphaned learner references, quiz score mismatches, stuck/unhashed sync events, and timestamps, persisting reports in `integrity_audits`.
  - Safe recovery defaults to `--dry-run`, supports verified SQLite hot-backup snapshots, applies only deterministic repairs (`recalculate_quiz_score`, `recover_stuck_processing`, `backfill_payload_hash`, `backfill_processed_at`), and logs immutable before/after snapshots to `recovery_audit_log`.
  - Protected Flask CLI commands: `flask integrity-audit [--json]` and `flask integrity-recovery [--dry-run | --apply] [--audit-id <id>]`.

- **Round 4 Durable Offline Synchronization & Reliability Engine (`services/event_lifecycle.py`, `services/sync_reliability.py`, `routes/sync.py`)**:
  - Tracks persistent per-event lifecycle (`pending`, `processing`, `processed`, `duplicate`, `retryable`, `rejected`, `conflict`), SHA-256 `payload_hash`, bounded retries (`MAX_SYNC_EVENT_RETRIES=3`), `recover_stuck_processing_events`, per-event `event_results` acknowledgements, and `GET /api/sync/events/<event_id>?student_id=...`.
  - Attaches `request_id` to all JSON error responses (`services/validation.py`, `app.py`).
  - See `docs/round4/` for full Round 4 audit, database, sync, security, and testing reports.

- **Backup, Restore & Recovery Engine (`services/backup_service.py`, `services/restore_service.py`, `cli/backup_cli.py`)**:
  - Exports student-isolated learning data (`learning_progress`, `quiz_attempts`, `quiz_responses`, `activity_events`, `notes`, `recommendations_snapshot`) with a deterministic SHA-256 checksum (`format_version="1.0"`, `schema_version="3.2"`).
  - Merge rules: skips duplicate `sync_event_id` / `event_id` / `(attempt_id, question_id)` records, preserves newer existing `learning_progress` and conflicting `activity_events` payloads, rejects missing FKs, and supports `--dry-run` rollback previews.
  - Exposed via protected Flask CLI commands (`flask backup-export`, `flask backup-validate`, `flask backup-restore`) rather than unauthenticated public HTTP routes.
  - Benchmark (`tests/benchmark_backup_restore.py`):
    - 100 records: Export `56.34 ms`, Validate `0.95 ms`, Restore `43.26 ms` (`30.3 KB`)
    - 1,000 records: Export `109.61 ms`, Validate `5.43 ms`, Restore `185.50 ms` (`293.97 KB`)
    - 10,000 records: Export `797.74 ms`, Validate `53.95 ms`, Restore `1,444.11 ms` (`2,939.48 KB`)

- **Student Notes & Lesson Search (`routes/notes.py`, `services/notes_service.py`, `routes/lessons.py`)**:
  - `GET/POST/PUT/PATCH/DELETE /api/notes` with ownership checks (`403`), idempotent `sync_event_id`, and `idx_notes_student_updated`.
  - `GET /api/lessons?q=<keyword>` for bilingual keyword search across lesson titles, summaries, and codes.

- **Round 3.1 Production Hardening & Observability**:
  - **Observability (`services/observability.py`)**: Assigns/propagates sanitized `X-Request-ID` headers on every request/response and logs structured latency (`request_id`, `method`, `path`, `status`, `duration_ms`) without logging secrets or answers.
  - **Database Lifecycle & Indexes (`database.py`, `services/database_health.py`)**: Added `db_session`/`db_transaction` context managers, `PRAGMA cache_size = -16000`, and composite indexes `idx_quiz_attempts_student_attempted` and `idx_activity_events_student_ts` (eliminating temp B-tree sorts).
  - **Progress Pagination (`services/progress_service.py`, `routes/progress.py`)**: Added `activity_page` (default `1`) and `activity_limit` (default `20`, max `100`) with `activity_pagination` metadata.
  - **AI Resilience & Rate Limiting (`services/ai_provider.py`, `services/rate_limiter.py`, `routes/assistant.py`, `routes/quiz.py`)**: Added `CircuitBreaker` (`AI_CIRCUIT_BREAKER_THRESHOLD=3`, `AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS=30.0`), `BoundedSemaphore` (`AI_MAX_CONCURRENT_REQUESTS=4`), transient `ConnectionError` retry (`AI_MAX_RETRIES=1`), sliding-window rate limits (`429`), and `sync_event_id` cross-student ownership protection (`409`).
  - **Progress & Revision Tracking (`services/progress_service.py`, `routes/progress.py`)**: `GET /api/progress` and `GET /api/progress/<student_id>` return completed/pending lessons, quiz scores, topic performance, recent activity, and `revision_count` history.
  - **AI-Generated Quiz Management (`services/quiz_service.py`, `routes/quiz.py`)**: `POST /api/quiz/generate` validates and stores AI-generated questions; `POST /api/quiz/submit` persists per-question rows in `quiz_responses` and returns explanations; `GET /api/quiz/attempts` returns attempt history.
  - **Deterministic Recommendations (`services/recommendation_service.py`, `routes/recommendations.py`)**: `GET /api/recommendations` ranks revision topics by repeated incorrect answers, low quiz averages, and incomplete lessons.
  - **AI Assistant Timeout & Error Hardening (`routes/assistant.py`)**: Supports `subject_context`, enforces `AI_PROVIDER_TIMEOUT_SECONDS` (`504`), and validates provider responses (`502`).
  - **Sync Conflict Detection (`routes/sync.py`)**: Detects conflicting `event_id` payloads and stale `client_timestamp` writes, preserving newer server state and logging `sync_status='conflict'` with `conflict_reason`.

- **Round 3 Extensions**:

## Offline Content Versioning & Incremental Lesson Sync

- **Schema & Triggers (`database.py`)**:
  - `lesson_change_log (version INTEGER PRIMARY KEY AUTOINCREMENT, lesson_id, operation, changed_at)` with index `idx_lesson_change_log_lesson_version (lesson_id, version)`.
  - SQLite `AFTER INSERT`, `AFTER UPDATE`, and `AFTER DELETE` triggers (`trg_lessons_after_insert`, `trg_lessons_after_update`, `trg_lessons_after_delete`) automatically record `'upsert'` and `'delete'` events whenever `lessons` changes.
  - Idempotent `_backfill_lesson_change_log` seeds initial `'upsert'` entries for pre-existing lessons without creating duplicates on repeated `init_db()` calls.
- **Deterministic Content Hashing (`services/lesson_sync.py`)**: Computes SHA-256 over canonical sorted JSON (`lesson_code`, `subject`, `grade`, `title`, `telugu_title`, `summary`, `content_en`, `content_te`, `version`), excluding transient timestamps.
- **Client Synchronization Workflow**:
  1. Call `GET /api/sync/lessons/manifest` to check `current_version`.
  2. If `local_version < current_version`, loop `GET /api/sync/lessons/changes?since_version=<local_version>&limit=100` while `has_more` is `true`, applying `'upsert'` and `'delete'` operations and updating `local_version = next_cursor`.

### Lesson Sync Benchmark Results (`tests/benchmark_lesson_sync.py`)

Measured comparing initial full download vs. incremental sync after 5 changes (4 updates, 1 delete):

| Catalog Size | Initial Full Sync Time | Full Payload Size | Incremental Sync Time (5 changes) | Incremental Payload Size |
| :--- | :--- | :--- | :--- | :--- |
| 100 lessons | 28.86 ms | 104.28 KB | 11.93 ms | 4.36 KB |
| 500 lessons | 39.96 ms | 526.54 KB | 12.40 ms | 4.36 KB |
| 1000 lessons | 67.25 ms | 1054.48 KB | 9.81 ms | 4.36 KB |


## Round 7: Unified Learner Evidence Service
- `GET /api/v1/students/<student_id>/evidence` — Filterable, paginated unified evidence across `learning_progress`, `quiz_attempts`, `activity_events`, `study_sessions`, `learning_goal_milestones`, `notes`, and derived recommendations.
- `GET /api/v1/students/<student_id>/evidence/summary` — Aggregated counts, completion, quiz accuracy, and study time summary.
- `GET /api/v1/students/<student_id>/evidence/history` — Chronological evidence timeline.
- `GET /api/v1/students/<student_id>/evidence/topics` — Subject and topic evidence aggregations.
- `GET /api/v1/students/<student_id>/evidence/types` — Supported evidence types and source table mappings.
- See `docs/round7/backend/` for full audit, API docs, security review, benchmark report, and testing report.
- `GET /api/v1/students/<student_id>/timeline` — Chronological daily-grouped learning timeline.
- `GET /api/v1/students/<student_id>/learning-summary` — Progress and consistency summary.
- `GET /api/v1/students/<student_id>/activity-report` — Evidence-backed activity report (JSON and formula-safe CSV).
- `GET /api/v1/students/<student_id>/topic-history` — Topic-level historical progression and score deltas.
- `GET /api/v1/students/<student_id>/progress-comparison` — Period-over-period progress comparison.
- `GET /api/v1/students/<student_id>/assessment-report` — Server-graded assessment history report without answer keys.
- `GET /api/v1/students/<student_id>/evidence/quality` — Non-destructive evidence quality and sync-readiness validation.
- `GET /api/v1/students/evidence/diagnostics` — Admin/internal-service diagnostics for evidence tables and indexes.

### Round 7 Revision Scheduling & Plan Generation
- `GET /api/v1/students/<student_id>/revision-schedule` — Upcoming, overdue, and historical revision tasks (`bucket`, `page`, `limit`, `include_frequency`).
- `POST /api/v1/students/<student_id>/revision-sessions` — Schedule a revision with `sync_event_id` idempotency and duplicate-active prevention.
- `PATCH /api/v1/students/<student_id>/revision-sessions/<revision_id>` — Complete (auto-scheduling next interval), reschedule, skip, miss, or cancel.
- `POST /api/v1/students/<student_id>/study-plans/generate` — Preview or save deterministic study + revision plans within daily study limits.
- `GET /api/v1/students/<student_id>/study-planning/analytics` — Deterministic goals, plans, sessions, and topic revision frequency analytics.

### Unified Notification & Event Management
- `GET /api/v1/students/<student_id>/notifications` — Paginated notifications and `unread_count`.
- `POST /api/v1/students/<student_id>/notifications/sync` — Event-driven sync or deduplicated creation.
- `PATCH /api/v1/students/<student_id>/notifications/<notification_id>/read` — Mark single notification read.
- `POST /api/v1/students/<student_id>/notifications/read-all` — Mark all notifications read.
- `GET / PUT /api/v1/students/<student_id>/notification-preferences` — Manage notification toggles and quiet hours.

### Background Job Processing & Admin Monitoring
- `POST / GET /api/v1/jobs`, `GET /api/v1/jobs/<job_id>`, `POST /api/v1/jobs/<job_id>/execute`, `POST /api/v1/jobs/<job_id>/retry`, `POST /api/v1/jobs/recover` — Persistent background job queue (`notification_sync`, `evidence_quality_scan`, `study_plan_analytics`).
- `GET /api/v1/admin/monitoring` — Unified admin database, sync, evidence, and job queue diagnostics.

### Round 8 Adaptive Multimodal Learning Studio
- `POST / GET /api/v1/multimodal/packages`, `GET / PATCH /api/v1/multimodal/packages/<package_id>`, `GET /api/v1/multimodal/packages/<package_code>/versions`
- `POST / GET /api/v1/multimodal/packages/<package_id>/assets`, `GET /api/v1/multimodal/packages/<package_id>/manifest`, `GET /api/v1/multimodal/sync/updates`
- `POST / GET /api/v1/students/<student_id>/multimodal-activities`
- `GET /api/v1/multimodal/packages/<package_code>/compare`, `POST /api/v1/multimodal/packages/<package_id>/manifest/verify`, `GET /api/v1/multimodal/health`

### Round 9 Integration Health & Data Governance
- `POST / GET /api/v1/integrations/events`, `GET /api/v1/integrations/health`, `PATCH /api/v1/integrations/events/<event_row_id>/resolve`
- `GET / PUT /api/v1/governance/retention-policy`, `GET /api/v1/governance/students/<student_id>/preview`, `GET /api/v1/governance/audit-log`
- `POST /api/v1/multimodal/packages/<package_id>/validate`, `GET /api/v1/multimodal/packages/incomplete`
