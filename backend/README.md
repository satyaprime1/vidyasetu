# VidyaSetu Backend (Round 1 Foundation)

Python + Flask + SQLite REST API foundation for **VidyaSetu – Offline-First AI Learning Companion** (Team HEXO ELITE).

## Directory Structure

```text
backend/
├── app.py              # Flask initialization, CORS, error handling, server entrypoint
├── config.py           # Environment-based application configuration
├── database.py         # SQLite connection, schema DDL, and initialization
├── requirements.txt    # Python dependencies
├── routes/
│   ├── __init__.py
│   └── health.py       # GET /api/health endpoint
├── tests/
│   ├── test_health.py  # Flask startup and /api/health tests
│   └── test_database.py# SQLite initialization, connectivity, and schema tests
├── API_CONTRACT.md     # Round 1 & planned Round 2+ REST API contracts
└── README.md           # Backend setup and architecture overview
```

## Setup & Startup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. (Optional) Configure environment variables:
   - `FLASK_HOST` (default: `127.0.0.1`)
   - `FLASK_PORT` (default: `5000`)
   - `FLASK_DEBUG` (default: `false`)
   - `DATABASE_PATH` (default: `backend/vidyasetu.db`)
   - `CORS_ORIGINS` (default: `http://localhost:5173,http://127.0.0.1:5173`)
4. Run the Flask server:
   ```bash
   python app.py
   ```
5. Run backend tests:
   ```bash
   python -m unittest discover -s tests -v
   ```

## SQLite Tables Initialized

- `lessons` — Class 8 curriculum lessons (English and Telugu)
- `learning_progress` — Per-student lesson progress and `sync_event_id`
- `quiz_attempts` — Student quiz scores, responses, and `sync_event_id`
- `activity_events` — Unique `event_id` activity log for future conflict-safe sync
- `notes` — Student study notes (`en`, `te`, or `bilingual`) and `sync_event_id`

See [API_CONTRACT.md](./API_CONTRACT.md) for full endpoint specifications.
