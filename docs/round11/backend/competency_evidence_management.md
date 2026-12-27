# Competency Evidence Management

- Table: `competency_evidence` with `UNIQUE (student_id, competency_code, source_module, source_record_id)`.
- Supports idempotent recording (`200` replay on duplicate provenance key), optional foreign-key validation against `assessments(id)` and `lessons(id)`, and filtering by `competency_code` and `verification_status`.
