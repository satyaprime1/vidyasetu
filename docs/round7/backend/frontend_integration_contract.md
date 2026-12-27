# Round 7 Frontend Integration Contract

Frontend dashboards (owned by Nihitha) can consume:
- `GET /api/v1/students/<student_id>/evidence` for paginated, filterable activity/evidence feeds
- `GET /api/v1/students/<student_id>/evidence/summary` for top-level KPI cards
- `GET /api/v1/students/<student_id>/evidence/history` for chronological timelines
- `GET /api/v1/students/<student_id>/evidence/topics` for subject/topic mastery breakdown
- `GET /api/v1/students/<student_id>/evidence/types` for filter dropdown options

All responses follow `{"status": "success", ...}` with `Authorization: Bearer <access_token>`.


## Timeline & Reporting Endpoints
- `GET /api/v1/students/<student_id>/timeline` — Daily grouped chronological timeline (`daily_groups`, `events`, `pagination`).
- `GET /api/v1/students/<student_id>/learning-summary` — Progress & consistency summary (`active_learning_days`, `longest_streak_days`, `inactivity_periods`).
- `GET /api/v1/students/<student_id>/activity-report?format=json|csv` — Paginated activity report or formula-safe CSV download.
- `GET /api/v1/students/<student_id>/topic-history` — Per-topic progression & score deltas.
- `GET /api/v1/students/<student_id>/progress-comparison` — Current vs previous period comparison deltas.
