# Explainable Early-Warning Learning Risk Engine

## Risk Indicators & Configurable Thresholds (`config.py`)
1. `prolonged_inactivity` (`RISK_INACTIVITY_DAYS=14`): Triggered only when prior activity exists and days since last activity >= threshold.
2. `declining_quiz_performance` (`RISK_DECLINING_QUIZ_DROP=15.0`, `RISK_MIN_QUIZ_ATTEMPTS_FOR_TREND=3`): Compares recent half vs earlier half quiz averages.
3. `repeated_incorrect_answers`: >= 3 incorrect responses in `quiz_responses`.
4. `low_lesson_completion` (`RISK_LOW_COMPLETION_PERCENT=40.0`): Evaluated when at least 2 lessons have been started.
5. `high_revision_frequency` (`RISK_HIGH_REVISION_COUNT=3`): Revision cycles >= threshold.
6. `sudden_activity_drop` (`RISK_ACTIVITY_DROP_RATIO=0.5`): Recent 7-day events <= 50% of prior 7-day events (when prior 7-day >= 4).

## Safeguards
- Missing/empty student histories return `risk_level: "Low"`, `insufficient_data: true`, and `indicators: []`.
- Every indicator includes `code`, `severity`, `evidence`, and `timestamp`.
