# Notification Integration Contract

- **Frontend (Nihitha):** Poll or trigger `POST /api/v1/students/<student_id>/notifications/sync` on reconnect, then fetch `GET /api/v1/students/<student_id>/notifications?unread_only=true` with `Authorization: Bearer <token>`.
- **AI / Internal Services (Sai Harshini):** Push system or learning alerts via `POST /api/v1/students/<student_id>/notifications/sync` using `X-Internal-Service-Key` and a deterministic `dedup_key`.
