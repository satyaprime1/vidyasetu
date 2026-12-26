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
│   ├── test_health.py                  # Round 1 health & 404 tests
│   ├── test_database.py                # Schema, connectivity, and idempotency tests
│   ├── test_lessons_and_progress.py    # Lesson listing/detail & progress tests
│   ├── test_quiz_and_sync.py           # Server quiz grading & batch sync tests
│   └── test_insights_and_assistant.py  # Insights calculation & AI interface tests
├── API_CONTRACT.md                     # Detailed endpoint request/response contract
└── README.md                           # Backend setup and architecture overview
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
