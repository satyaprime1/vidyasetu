# Round 8 Frontend Integration Contract

Frontend (Nihitha) can integrate student notifications using `Authorization: Bearer <token>`:
- `POST /api/v1/students/<student_id>/notifications/sync` on reconnect/login.
- `GET /api/v1/students/<student_id>/notifications?unread_only=true` for badge count (`unread_count`) and paginated list.
- `PATCH /api/v1/students/<student_id>/notifications/<notification_id>/read` and `POST .../read-all`.
- `GET` / `PUT /api/v1/students/<student_id>/notification-preferences`.
