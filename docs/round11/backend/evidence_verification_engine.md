# Learning Evidence Verification & Provenance Integrity Engine

**Service:** `backend/services/evidence_verification_service.py`  
**Routes:** `backend/routes/competency_passport.py`

## Capabilities
1. **Cross-Source Reference Verification (`verify_evidence_references`):**
   - Validates `<source_table>:<id>` references across all 12 SQLite evidence tables (`learning_progress`, `quiz_attempts`, `activity_events`, `study_sessions`, `learning_goal_milestones`, `notes`, `assessment_attempts`, `multimodal_activities`, `learning_journey_activities`, `peer_teaching_sessions`, `socratic_discussion_messages`, `competency_evidence`).
   - Classifies references into `valid_refs`, `missing_refs`, `ownership_mismatches`, `invalid_format_refs`, and `duplicate_refs`.
2. **Skill Passport Verification Guard:**
   - Integrated into `upsert_skill_passport_entry` so entries cannot be marked `verified` if any `evidence_refs` are missing, invalid, or belong to another student.
3. **Authorised Competency Verification (`verify_competency_evidence_record`):**
   - Restricted to admins and `X-Internal-Service-Key` callers (`403` for students) via `PATCH /api/v1/competencies/evidence/<evidence_id>/verify`.
4. **Student Evidence Integrity Audit (`audit_student_evidence_integrity`):**
   - Summarizes competency verification counts and flags any Skill Passport entries with invalid or mismatched evidence references via `GET /api/v1/students/<student_id>/evidence/integrity-report`.
