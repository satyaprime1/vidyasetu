# Learning Insights & Early-Warning Benchmarks (Round 5)

Measured via `backend/tests/benchmark_learning_insights.py` with `cache_ttl_seconds=0` (cold SQLite queries) across synthetic `activity_events` datasets on Windows:

| Dataset (`activity_events`) | Student Overview (ms) | Topic Aggregation (ms) | Trend Calculation (ms) | Risk Evaluation (ms) |
|---:|---:|---:|---:|---:|
| 100 rows | 5.92 ms | 4.34 ms | 4.04 ms | 4.33 ms |
| 1,000 rows | 7.76 ms | 4.70 ms | 7.40 ms | 5.39 ms |
| 10,000 rows | 13.07 ms | 5.61 ms | 9.73 ms | 8.17 ms |

## Observations
- `idx_activity_events_student_ts (student_id, client_timestamp DESC, id DESC)` and `idx_quiz_responses_attempt_correct (attempt_id, is_correct)` keep overview, trend, and risk queries under `14 ms` even at `10,000` activity rows.
- Bounded in-memory TTL caching (`INSIGHTS_CACHE_TTL_SECONDS=15.0`, max 256 entries) avoids repeated aggregation on hot student views while supporting explicit `invalidate_insights_cache(student_id)`.
