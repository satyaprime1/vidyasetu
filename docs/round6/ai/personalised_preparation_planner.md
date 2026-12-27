# Personalised Exam Preparation Planner

**Modules:** `ai/exam_intelligence/preparation_planner.py`, `ai/exam_intelligence/readiness_explainer.py`

- `generate_preparation_plan()` orders study steps as: (1) `prerequisite_repair` -> (2) `targeted_revision` -> (3) `new_syllabus_coverage` -> (4) mock exam checkpoint.
- Never fabricates `exam_date`, `days_until_exam`, or `daily_study_minutes` when not supplied (`None`).
- `explain_readiness_gaps()` provides per-topic `chapter`, `status`, `reason`, `why_it_matters`, `prerequisite_involved`, and `recommended_activity`.
