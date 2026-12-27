# Round 7 API Documentation — Unified Learner Evidence

All endpoints are registered under `/api/v1/students` in `backend/routes/learner_evidence.py` and documented in `docs/round5/backend/openapi.json` (`67` total operations).

## Endpoints
1. `GET /api/v1/students/<student_id>/evidence`
   - Query params: `page`, `limit`, `evidence_type`, `source_table`, `lesson_id`, `subject`, `start_date`, `end_date`, `sort_order` (`asc`/`desc`), `include_recommendations` (`true`/`false`).
2. `GET /api/v1/students/<student_id>/evidence/summary`
   - Query params: `start_date`, `end_date`, `include_recommendations`.
3. `GET /api/v1/students/<student_id>/evidence/history`
   - Query params: `page`, `limit`, `evidence_type`, `lesson_id`, `subject`, `start_date`, `end_date`, `sort_order`.
4. `GET /api/v1/students/<student_id>/evidence/topics`
   - Query params: `subject`, `start_date`, `end_date`.
5. `GET /api/v1/students/<student_id>/evidence/types`
   - Returns supported evidence types and source table mappings.

## Authorization
- Requires valid Bearer token (`@require_auth` + `resolve_authorized_student_id`) OR valid `X-Internal-Service-Key` header.
- Returns `401` when unauthenticated, `403` when accessing another student's records, and `400` on invalid query parameters.
