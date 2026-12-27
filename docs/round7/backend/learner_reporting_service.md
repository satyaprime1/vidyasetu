# Evidence-Backed Learner Reporting Service (`Round 7`)

**Module:** `backend/services/learner_reporting_service.py`

## Overview
Generates structured, evidence-backed reports without duplicating Round 5 `learning_reports_service.py` (which handles insights/cohort/risk reports). Reuses `export_rows_to_csv` from `learning_reports_service.py` for formula-safe CSV serialization.

## Supported Reports
1. `build_learner_activity_report`: Paginated activity evidence + progress/consistency summary + `generated_at` UTC timestamp.
2. `build_assessment_history_report`: Server-graded `quiz_attempt` evidence with response accuracy metadata (`correct_responses`, `incorrect_responses`), never exposing `correct_option` or raw `answers_json`.
3. `build_topic_progress_report`: Topic-level progression and score/progress deltas.
4. `export_learner_activity_report_csv`: Formula-injection-safe CSV export (`=`, `+`, `-`, `@`, `\t`, `\r` prefixed with `'`).
