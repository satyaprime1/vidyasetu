# Feature Selection — Unified Notification & Event Management

## Why This Feature
- **Zero Duplication:** No notification tables, services, or routes exist in VidyaSetu.
- **High Student & Integration Value:** Connects overdue revisions (`revision_schedule`), published assessment results (`assessment_attempts`), resolved reviews (`assessment_reviews`), and offline sync conflicts (`activity_events`) into actionable student notifications.
- **Clean Team Boundaries:** Backend-only service & APIs; Nihitha's frontend can render the notification bell/preferences directly, and Sai Harshini's internal services can trigger notifications via `X-Internal-Service-Key`.

## Planned Deliverables
1. `notifications` and `notification_preferences` tables in `backend/database.py` + `services/database_health.py`.
2. `backend/services/notification_service.py` (preferences, idempotent creation with `dedup_key`, event-driven sync, paginated retrieval, read/read-all).
3. `backend/routes/notifications.py` (6 REST endpoints under `/api/v1/students/<student_id>/notifications*` and `/notification-preferences`).
4. `backend/tests/test_notifications.py` + `backend/benchmarks/benchmark_notifications.py` + `docs/major_contribution/*`.
