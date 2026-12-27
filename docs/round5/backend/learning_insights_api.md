# Learning Insights, Risk & Reporting API Reference

All endpoints require `Authorization: Bearer <access_token>`. Student endpoints enforce ownership (`403 Forbidden` on cross-student access); cohort overview endpoints require `role == "admin"`.

## Endpoints
1. `GET /api/insights/student/<student_id>` — Query: `activity_page`, `activity_limit`, `reference_date`. Returns `lesson_summary`, `quiz_summary`, `activity_summary`, `period_comparison`, `incomplete_lessons`, and paginated `recent_activity`.
2. `GET /api/insights/student/<student_id>/trends` — Query: `days` (`1..365`), `reference_date`. Returns `trend_direction` (`improving`, `declining`, `stable`, `insufficient_data`), `quiz_trends`, and `activity_trends`.
3. `GET /api/insights/student/<student_id>/risk` — Query: `reference_date`. Returns `risk_level` (`Low`, `Medium`, `High`), `risk_score`, `insufficient_data`, `needs_support`, `indicators` (with `code`, `severity`, `evidence`, `timestamp`), and `thresholds_used`.
4. `GET /api/insights/student/<student_id>/topics` — Returns per-subject `total_lessons`, `completed_lessons`, `completion_rate_percent`, `quiz_attempts`, `average_quiz_score`, `incorrect_responses`, `classification` (`strength`, `weakness`, `developing`, `unattempted`), plus `strengths` and `weaknesses`.
5. `GET /api/insights/student/<student_id>/report` — Query: `format=json|csv`, `reference_date`. CSV exports neutralize formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`), bound rows to `CSV_EXPORT_MAX_ROWS`, and never expose answer keys.
6. `GET /api/insights/overview` — Admin only. Query: `limit` (`1..200`), `offset`. Returns cohort summary across students.
7. `GET /api/insights/overview/report` — Admin only. Query: `format=json|csv`, `reference_date`. Returns cohort report including `students_requiring_attention`.

## Configurable Risk Thresholds (`backend/config.py`)
- `RISK_INACTIVITY_DAYS` (`14`)
- `RISK_DECLINING_QUIZ_DROP` (`15.0`)
- `RISK_LOW_COMPLETION_PERCENT` (`40.0`)
- `RISK_MIN_QUIZ_ATTEMPTS_FOR_TREND` (`3`)
- `RISK_HIGH_REVISION_COUNT` (`3`)
- `RISK_ACTIVITY_DROP_RATIO` (`0.5`)
