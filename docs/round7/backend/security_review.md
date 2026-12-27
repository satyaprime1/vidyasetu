# Round 7 Security Review

1. **Student Ownership Isolation:** `_authorize_student_or_internal_service` enforces Bearer authentication (`authenticate_request`) and `resolve_authorized_student_id(cleaned_id)` so students cannot query another student's evidence (`403 Forbidden`), while admins and authorized internal services (`X-Internal-Service-Key` via constant-time `hmac.compare_digest`) are permitted.
2. **Quiz Answer-Key Protection:** `quiz_attempt` evidence queries aggregate `quiz_responses` counts (`response_count`, `correct_responses`, `incorrect_responses`) and **never** expose `quiz_questions.correct_option` or raw `answers_json`.
3. **Parameterized SQL & Input Validation:** All SQL queries use bound parameters (`?`); `validate_evidence_filters` validates `evidence_type`, `source_table`, `lesson_id`, `subject`, `start_date`, `end_date`, and `sort_order`.

4. **Formula-Safe CSV Export:** `export_learner_activity_report_csv` delegates to `services/learning_reports_service.export_rows_to_csv` which neutralizes spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) and sanitizes `Content-Disposition` filenames with `_SAFE_FILENAME_RE`.
