# Round 8 Performance Report

Measured with `backend/benchmarks/benchmark_notifications.py`:
- `100` notifications: `list_unread=12.535ms`, `mark_all_read=87.806ms`
- `1,000` notifications: `list_unread=10.865ms`, `mark_all_read=94.621ms`
- `10,000` notifications: `list_unread=11.180ms`, `mark_all_read=148.711ms`

Composite index `idx_notifications_student_read` keeps paginated unread retrieval ~11 ms at 10,000 rows.
