# VidyaSetu Round 5 Learning Insights & Early-Warning Audit

## 1. Existing Capabilities Reused
- `GET /api/insights` (`routes/insights.py`): Basic summary (`total_lessons`, `completed_lessons`, `quiz_attempts`, `average_quiz_score`, `topics_requiring_revision`). Preserved intact for backward compatibility.
- `services/recommendation_service.py`: Deterministic per-lesson revision recommendations (not duplicated).
- `services/authorization.py`: `require_auth`, `resolve_authorized_student_id` (`student` and `admin` roles; no separate `teacher` role exists yet, so educator/overview endpoints are restricted to `admin`).
- `docs/round5/backend/openapi.json` & `flask api-contract-check`: Executable OpenAPI 3.1 contract verification.

## 2. Genuinely Missing Capabilities
- No time-windowed progress comparison (recent vs previous period), quiz performance trend series, or topic-wise strength/weakness aggregation.
- No explainable early-warning learning risk classifier (`Low`, `Medium`, `High`) with configurable thresholds, evidence, and small-dataset safeguards.
- No authorized educator/admin cohort overview (`GET /api/insights/overview`) or safe CSV report export (`quiz_responses` / `learning_progress` / `activity_events` without exposing answer keys).

## 3. Architecture Plan
1. **Configurable Risk Thresholds (`config.py`)**: `RISK_INACTIVITY_DAYS`, `RISK_DECLINING_QUIZ_DROP`, `RISK_LOW_COMPLETION_PERCENT`, `RISK_MIN_QUIZ_ATTEMPTS_FOR_TREND`, `RISK_HIGH_REVISION_COUNT`, `INSIGHTS_CACHE_TTL_SECONDS`, `CSV_EXPORT_MAX_ROWS`.
2. **Justified Composite Index (`database.py`)**: `idx_activity_events_student_ts` on `activity_events (student_id, client_timestamp DESC, id DESC)` (only if not already present) to speed up 10,000-row activity-history pagination and window comparisons.
3. **Services**:
   - `backend/services/learning_insights_service.py`: activity summaries, completion rates, quiz trends, topic strengths/weaknesses, consistency/frequency, period comparisons, and bounded TTL cache (`invalidate_insights_cache(student_id)`).
   - `backend/services/learning_risk_service.py`: deterministic, explainable `Low`/`Medium`/`High` risk engine with evidence, timestamps, and small-dataset safeguards.
   - `backend/services/learning_reports_service.py`: JSON + safe CSV teacher-ready reports (CSV injection neutralization, bounded rows, no answer keys/secrets).
4. **Routes (`backend/routes/learning_insights.py`)**:
   - `GET /api/insights/student/<student_id>`
   - `GET /api/insights/student/<student_id>/trends`
   - `GET /api/insights/student/<student_id>/risk`
   - `GET /api/insights/student/<student_id>/topics`
   - `GET /api/insights/student/<student_id>/report` (`format=json|csv`)
   - `GET /api/insights/overview` (`admin` only)
   - `GET /api/insights/overview/report` (`admin` only, `format=json|csv`)
