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


## Adaptive Multimodal Learning Studio (`/api/v1/multimodal/...` & `/api/v1/students/...`)
- `POST / GET /api/v1/multimodal/packages`
- `GET / PATCH /api/v1/multimodal/packages/<package_id>`
- `GET /api/v1/multimodal/packages/<package_code>/versions`
- `POST / GET /api/v1/multimodal/packages/<package_id>/assets`
- `GET /api/v1/multimodal/packages/<package_id>/manifest`
- `GET /api/v1/multimodal/sync/updates`
- `POST / GET /api/v1/students/<student_id>/multimodal-activities`
- `GET /api/v1/multimodal/packages/<package_code>/compare` (`from_version`, `to_version`)
- `POST /api/v1/multimodal/packages/<package_id>/manifest/verify` (`manifest_checksum`)
- `GET /api/v1/multimodal/health` (admin / internal service)
