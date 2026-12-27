# Round 11 Security Review

- **Student Isolation:** `resolve_authorized_student_id` enforces student-only access on evidence, competencies, skill passport, curriculum-evidence, and learning-pattern endpoints.
- **Verification Integrity:** Students receive `403 Forbidden` if attempting to mark `ai_inferred_competency` or passport entries as `verified`; only admins or `X-Internal-Service-Key` verifiers are permitted.
- **Group & Discussion Access Control:** Non-members receive `403` on group details/history; non-participants receive `403` on Socratic discussion messages and peer teaching updates.
- **Moderation:** Hidden messages are excluded from participant message retrieval; moderation endpoint requires admin or internal service key.
