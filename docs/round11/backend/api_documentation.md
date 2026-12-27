# Round 11 API Documentation

All 28 new paths (32 operations) are registered in `backend/routes/competency_passport.py` and `backend/routes/collaboration.py` and documented in `docs/round5/backend/openapi.json`:
- `GET /api/v1/unified-evidence/sources`
- `GET /api/v1/students/<student_id>/unified-evidence`
- `GET /api/v1/students/<student_id>/unified-evidence/summary`
- `GET /api/v1/students/<student_id>/unified-evidence/export`
- `POST /api/v1/students/<student_id>/evidence/verify-references`
- `GET /api/v1/students/<student_id>/evidence/integrity-report`
- `POST|GET /api/v1/students/<student_id>/competencies/evidence`
- `PATCH /api/v1/competencies/evidence/<evidence_id>/verify`
- `GET|POST /api/v1/students/<student_id>/skill-passport`
- `GET /api/v1/students/<student_id>/skill-passport/history`
- `GET /api/v1/students/<student_id>/curriculum-evidence`
- `GET /api/v1/students/<student_id>/learning-patterns/evidence`
- `POST|GET /api/v1/learning-groups`, `GET /api/v1/learning-groups/<group_id>`, `PATCH /api/v1/learning-groups/<group_id>/status`, `GET /api/v1/learning-groups/<group_id>/activity-summary`, `POST /api/v1/learning-groups/<group_id>/members`, `DELETE /api/v1/learning-groups/<group_id>/members/<target_student_id>`, `PATCH /api/v1/learning-groups/<group_id>/members/<target_student_id>/role`, `GET /api/v1/learning-groups/<group_id>/history`
- `POST|GET /api/v1/peer-teaching/sessions`, `PATCH /api/v1/peer-teaching/sessions/<session_id>`
- `POST /api/v1/socratic-discussions`, `POST /api/v1/socratic-discussions/<discussion_id>/participants`, `GET|POST /api/v1/socratic-discussions/<discussion_id>/messages`, `PATCH /api/v1/socratic-discussions/messages/<message_id>/moderation`, `POST /api/v1/socratic-discussions/<discussion_id>/close`
