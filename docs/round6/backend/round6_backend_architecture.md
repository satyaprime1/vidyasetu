# Round 6 Backend Architecture

Builds directly on the Round 5 baseline (`9672fc2`) without duplicating existing services:
- **Observability & Error Hardening (`services/observability.py`, `app.py`)**: Standard security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store` on sensitive routes) + global `Exception` JSON error handler with `request_id`.
- **Readiness Separation (`routes/health.py`)**: `GET /api/health/ready` separates app liveness from SQLite + AI provider readiness while keeping `details=true` restricted to `admin`.
- **Sync Conflict Review (`services/sync_reliability.py`, `routes/sync.py`)**: `GET /api/sync/conflicts` and `POST /api/sync/conflicts/<event_id>/resolve` for manual-review conflict resolution.
- **AI Context Interface (`services/ai_context_service.py`, `routes/assistant.py`)**: `GET /api/assistant/context/<student_id>` providing authorized student context to Sai Harshini's AI layer.
