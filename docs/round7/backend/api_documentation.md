# Round 7 API Documentation — Unified Learner Evidence, Timeline & Reporting

All 10 Round 7 endpoints are registered under `/api/v1/students` in `backend/routes/learner_evidence.py` and documented in `docs/round5/backend/openapi.json` (`72` total operations).

## Evidence Endpoints
1. `GET /api/v1/students/<student_id>/evidence`
2. `GET /api/v1/students/<student_id>/evidence/summary`
3. `GET /api/v1/students/<student_id>/evidence/history`
4. `GET /api/v1/students/<student_id>/evidence/topics`
5. `GET /api/v1/students/<student_id>/evidence/types`

## Timeline & Reporting Endpoints
6. `GET /api/v1/students/<student_id>/timeline` — `page`, `limit`, `evidence_type`, `lesson_id`, `subject`, `start_date`, `end_date`, `sort_order`, `include_recommendations`
7. `GET /api/v1/students/<student_id>/learning-summary` — `start_date`, `end_date`, `include_recommendations`
8. `GET /api/v1/students/<student_id>/activity-report` — `page`, `limit`, `subject`, `start_date`, `end_date`, `format` (`json` or `csv`)
9. `GET /api/v1/students/<student_id>/topic-history` — `subject`, `start_date`, `end_date`
10. `GET /api/v1/students/<student_id>/progress-comparison` — `start_date`, `end_date`, `compare_start_date`, `compare_end_date`

## Authorization
- Requires valid Bearer token (`@require_auth` + `resolve_authorized_student_id`) OR valid `X-Internal-Service-Key` header.
- Returns `401` when unauthenticated, `403` when accessing another student's records, and `400` on invalid query parameters.


## Quality, Diagnostics & Assessment Report Endpoints
11. `GET /api/v1/students/<student_id>/assessment-report` — Server-graded assessment history report (`page`, `limit`, `subject`, `start_date`, `end_date`).
12. `GET /api/v1/students/<student_id>/evidence/quality` — Non-destructive learner evidence quality & sync-readiness report (`start_date`, `end_date`, `limit`).
13. `GET /api/v1/students/evidence/diagnostics` — Admin / internal-service diagnostics for evidence tables and indexes.
