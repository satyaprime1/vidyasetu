# Round 7 Performance Report

**Benchmark Script:** `backend/benchmarks/benchmark_learner_evidence.py`

| Dataset Size | `query_learner_evidence` (page=1, limit=20) | `get_learner_evidence_summary` | `get_learner_evidence_by_topic` |
|---:|---:|---:|---:|
| 100 records | 19.466 ms | 31.746 ms | 16.970 ms |
| 1,000 records | 44.001 ms | 39.757 ms | 37.004 ms |
| 10,000 records | 199.473 ms | 308.546 ms | 271.801 ms |

All operations remain sub-second up to 10,000 records per student using SQLite `WHERE` pushdown on `student_id` and existing composite indexes.
