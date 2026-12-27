# Student Learning Intelligence Architecture (Round 5)

## Service Responsibilities
- `services/learning_insights_service.py`: Daily/weekly/monthly summaries, completion rates, period comparisons, stopped-progressing detection, quiz/activity trends, topic strengths/weaknesses, cohort overview, and bounded TTL caching (`invalidate_insights_cache` hooked into `/api/progress`, `/api/quiz/submit`, and `/api/sync`).
- `services/learning_risk_service.py`: Deterministic `Low`/`Medium`/`High` early-warning risk classifier with configurable thresholds and small-dataset safeguards.
- `services/learning_goals_service.py`: Extends `study_goals` with `title`, `deadline`, `status`, `learning_goal_milestones`, and `learning_goal_history`.
- `services/learning_reports_service.py`: JSON and formula-safe CSV export.
- `routes/learning_insights.py`: Thin, `@require_auth()`-protected HTTP layer enforcing student ownership and admin-only cohort access.
