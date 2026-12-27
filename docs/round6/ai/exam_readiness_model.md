# Evidence-Based Exam Readiness Model

**Module:** `ai/exam_intelligence/readiness_evaluator.py`

- **Insufficient-Evidence Guard:** Requires at least 2 syllabus topics with >= 2 attempts and >= 3 total attempts; otherwise returns `readiness_status="insufficient_evidence"`, `readiness_index=None`, `confidence="low"`.
- **Scoring Formula (0–100 `readiness_index`):**
  - `0.30 * coverage_score` + `0.35 * coverage_adjusted_mastery` + `0.20 * retention_stability` + `0.15 * mock_or_applied_score`.
- **Readiness Bands:** `exam_ready` (>= 75.0 with no `Requires Revision` topics), `developing` (>= 50.0), `early_preparation` (< 50.0).
- **Disclaimer:** Explicitly labelled as a preparation estimate, never a predicted examination score.
