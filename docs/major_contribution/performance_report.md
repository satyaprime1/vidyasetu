# Notification Performance Report

**Benchmark Script:** `backend/benchmarks/benchmark_notifications.py`

| Dataset Size | `list_student_notifications` (`unread_only=True`, `limit=20`) | `mark_all_notifications_read` |
|---:|---:|---:|
| 100 notifications | 12.535 ms | 87.806 ms |
| 1,000 notifications | 10.865 ms | 94.621 ms |
| 10,000 notifications | 11.180 ms | 148.711 ms |

`idx_notifications_student_read` keeps paginated unread retrieval ~11 ms from 100 to 10,000 notifications.
