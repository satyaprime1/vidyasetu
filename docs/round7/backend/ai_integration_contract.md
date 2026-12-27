# Round 7 AI Integration Contract

AI services (owned by Sai Harshini) can retrieve unified learner evidence via:
- `GET /api/v1/students/<student_id>/evidence`
- `GET /api/v1/students/<student_id>/evidence/summary`
- `GET /api/v1/students/<student_id>/evidence/topics`

Authentication: pass `X-Internal-Service-Key` matching `INTERNAL_SERVICE_API_KEY` (or a valid Bearer token). No AI provider logic was added or modified in Round 7.
