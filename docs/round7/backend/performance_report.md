# Round 7 Performance Report

## 1. Unified Learner Evidence (`backend/benchmarks/benchmark_learner_evidence.py`)
| Dataset Size | `query_learner_evidence` (page=1, limit=20) | `get_learner_evidence_summary` | `get_learner_evidence_by_topic` |
|---:|---:|---:|---:|
| 100 records | 19.466 ms | 31.746 ms | 16.970 ms |
| 1,000 records | 44.001 ms | 39.757 ms | 37.004 ms |
| 10,000 records | 199.473 ms | 308.546 ms | 271.801 ms |

## 2. Timeline & Reporting (`backend/benchmarks/benchmark_learner_intelligence.py`)
| Dataset Size | `build_learner_timeline` | `get_learner_progress_summary` | `get_topic_learning_history` | `compare_learner_progress_periods` | `build_learner_activity_report` |
|---:|---:|---:|---:|---:|---:|
| 100 records | 14.957 ms | 17.904 ms | 14.910 ms | 28.554 ms | 26.434 ms |
| 1,000 records | 40.544 ms | 41.692 ms | 36.696 ms | 54.545 ms | 62.121 ms |
| 10,000 records | 192.898 ms | 250.716 ms | 248.361 ms | 387.203 ms | 524.937 ms |

All operations execute in ~0.5 seconds or less even at 10,000 records per student.
