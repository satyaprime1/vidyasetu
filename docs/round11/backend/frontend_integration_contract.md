# Round 11 Frontend Integration Contract (Nihitha)

Authentication: `Authorization: Bearer <access_token>`.
- Unified Evidence & Sources: `GET /api/v1/unified-evidence/sources`, `GET /api/v1/students/<student_id>/unified-evidence`
- Skill Passport: `GET /api/v1/students/<student_id>/skill-passport`
- Learning Groups: `POST|GET /api/v1/learning-groups`, `GET /api/v1/learning-groups/<group_id>`, `POST /api/v1/learning-groups/<group_id>/members`, `DELETE .../members/<target_student_id>`, `PATCH .../members/<target_student_id>/role`, `GET .../history`
- Peer Teaching: `POST|GET /api/v1/peer-teaching/sessions`, `PATCH /api/v1/peer-teaching/sessions/<session_id>`
- Socratic Discussions: `POST /api/v1/socratic-discussions`, `GET|POST /api/v1/socratic-discussions/<discussion_id>/messages`, `POST /api/v1/socratic-discussions/<discussion_id>/close`
