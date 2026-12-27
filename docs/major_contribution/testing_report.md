# Notification Testing Report

**Test Suite:** `backend/tests/test_notifications.py`
- `test_preferences_dedup_event_sync_and_read_state`: Verifies event-driven sync (`revision_due`, `sync_conflict`), `dedup_key` replay idempotency, preference-based suppression, quiet hours validation, cross-student `403`, single read, and bulk read-all.
- `test_notification_api_endpoints_and_security`: Verifies `401`/`403`, internal-service notification creation (`201`), pagination/unread count, `PATCH .../read`, `POST .../read-all`, and `GET`/`PUT .../notification-preferences`.
- `flask api-contract-check`: `102` registered / `102` documented OpenAPI operations (`0` breaking changes).
