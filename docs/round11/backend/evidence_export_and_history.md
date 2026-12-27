# Unified Learning Evidence Summary, Export & Skill Passport History

- `GET /api/v1/students/<student_id>/unified-evidence/summary`: Returns total record counts and breakdowns by `evidence_type`, `source_table`, and `verification_status` across all 13 unified evidence sources.
- `GET /api/v1/students/<student_id>/unified-evidence/export`: Exports filtered unified evidence as JSON (`?format=json`) or formula-injection-sanitized CSV (`?format=csv`).
- `GET /api/v1/students/<student_id>/skill-passport/history`: Returns paginated full Skill Passport version history (`skill_passport_history`).
