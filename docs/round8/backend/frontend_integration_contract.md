# Round 8 Frontend Integration Contract

Frontend (Nihitha) can integrate student notifications using `Authorization: Bearer <token>`:
- `POST /api/v1/students/<student_id>/notifications/sync` on reconnect/login.
- `GET /api/v1/students/<student_id>/notifications?unread_only=true` for badge count (`unread_count`) and paginated list.
- `PATCH /api/v1/students/<student_id>/notifications/<notification_id>/read` and `POST .../read-all`.
- `GET` / `PUT /api/v1/students/<student_id>/notification-preferences`.

- **Multimodal Studio (Nihitha — Frontend):** Fetch `GET /api/v1/multimodal/packages/<id>/manifest` for offline packages, `GET /api/v1/multimodal/sync/updates` for incremental sync, and `POST /api/v1/students/<student_id>/multimodal-activities` for activity tracking.
