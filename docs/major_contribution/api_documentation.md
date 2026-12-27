# Notification API Documentation

1. `GET /api/v1/students/<student_id>/notifications` — `unread_only` (`true`/`false`), `notification_type`, `page`, `limit`.
2. `POST /api/v1/students/<student_id>/notifications/sync` — Event-driven sync (`reference_date`) or direct deduplicated creation (`notification_type`, `title`, `message`, `dedup_key`).
3. `PATCH /api/v1/students/<student_id>/notifications/<notification_id>/read` — Mark a notification as read.
4. `POST /api/v1/students/<student_id>/notifications/read-all` — Mark all unread notifications as read.
5. `GET /api/v1/students/<student_id>/notification-preferences` — Retrieve preferences.
6. `PUT /api/v1/students/<student_id>/notification-preferences` — Update boolean toggles and `quiet_hours_start`/`quiet_hours_end` (`HH:MM`).
