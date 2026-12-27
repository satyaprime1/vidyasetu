# Notification Security Review

- All 6 endpoints enforce `_authorize_student_or_internal`: Bearer token ownership (`resolve_authorized_student_id`) or valid `X-Internal-Service-Key`.
- Unauthenticated requests receive `401`; cross-student requests receive `403`.
- All SQL queries are parameterized (`?`); `quiet_hours_start`/`quiet_hours_end` require paired `HH:MM` format.
- `mark_notification_read` verifies ownership before updating `is_read` and preserves original `read_at`.
