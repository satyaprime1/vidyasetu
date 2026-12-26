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
│   ├── sync.py                         # POST /api/sync (savepoint-isolated batch sync)
│   ├── insights.py                     # GET /api/insights
│   └── assistant.py                    # POST /api/assistant (AI provider interface)
├── services/
│   ├── __init__.py
│   ├── ai_provider.py                  # AssistantProvider interface for Sai Harshini's AI integration
│   └── validation.py                   # Reusable JSON/type validation and error helpers
├── tests/
│   ├── test_health.py                        # Round 1 health & 404 tests
│   ├── test_database.py                      # Schema, connectivity, and idempotency tests
│   ├── test_lessons_and_progress.py          # Lesson listing/detail & progress tests
│   ├── test_quiz_and_sync.py                 # Server quiz grading & batch sync tests
│   ├── test_insights_and_assistant.py        # Insights calculation & AI interface tests
│   ├── test_lesson_pagination.py             # Paginated lesson catalog & index tests
│   └── test_sync_performance_and_concurrency.py # Batch limits, concurrency, WAL & sync tests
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

*API Compatibility*: All Round 1 and Round 2 response fields and status codes remain unchanged, with `413 Payload Too Large` added when a batch exceeds `MAX_SYNC_BATCH_SIZE`.
