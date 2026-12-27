# Round 8 API Documentation (`109` Total OpenAPI Operations)

## Notifications (`/api/v1/students/<student_id>/...`)
- `GET /api/v1/students/<student_id>/notifications`
- `POST /api/v1/students/<student_id>/notifications/sync`
- `PATCH /api/v1/students/<student_id>/notifications/<notification_id>/read`
- `POST /api/v1/students/<student_id>/notifications/read-all`
- `GET /api/v1/students/<student_id>/notification-preferences`
- `PUT /api/v1/students/<student_id>/notification-preferences`

## Background Jobs & Admin Monitoring (`/api/v1/...`)
- `POST /api/v1/jobs` (admin/internal service)
- `GET /api/v1/jobs` (admin/internal service)
- `GET /api/v1/jobs/<job_id>` (admin/internal service)
- `POST /api/v1/jobs/<job_id>/execute` (admin/internal service)
- `POST /api/v1/jobs/<job_id>/retry` (admin/internal service)
- `POST /api/v1/jobs/recover` (admin/internal service)
- `GET /api/v1/admin/monitoring` (admin/internal service)
