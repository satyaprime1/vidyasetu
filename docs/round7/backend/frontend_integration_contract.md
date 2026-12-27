# Round 7 Frontend Integration Contract

Frontend dashboards (owned by Nihitha) can consume:
- `GET /api/v1/students/<student_id>/evidence` for paginated, filterable activity/evidence feeds
- `GET /api/v1/students/<student_id>/evidence/summary` for top-level KPI cards
- `GET /api/v1/students/<student_id>/evidence/history` for chronological timelines
- `GET /api/v1/students/<student_id>/evidence/topics` for subject/topic mastery breakdown
- `GET /api/v1/students/<student_id>/evidence/types` for filter dropdown options

All responses follow `{"status": "success", ...}` with `Authorization: Bearer <access_token>`.
