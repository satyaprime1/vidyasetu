# Managed Backup & Disaster Recovery Benchmarks (Round 4.2)

Measured using `backend/tests/benchmark_backup_lifecycle.py` on Windows with `E:\round 1\backend\.venv\Scripts\python.exe` against temporary SQLite databases seeded with `activity_events` rows.

| Dataset Size (`activity_events`) | Backup Size (bytes) | Create Backup (ms) | Verify Backup (ms) | Restore Check (ms) | Execute Restore (ms) | Valid |
|---:|---:|---:|---:|---:|---:|---|
| 100 rows | 278,528 | 71.47 ms | 63.12 ms | 100.11 ms | 310.74 ms | True |
| 1,000 rows | 598,016 | 82.11 ms | 46.27 ms | 102.56 ms | 310.29 ms | True |
| 5,000 rows | 1,974,272 | 148.15 ms | 101.57 ms | 213.32 ms | 461.77 ms | True |

## Observations
- SQLite hot backup creation scales sub-linearly from 71.47 ms (100 rows) to 148.15 ms (5,000 rows) for a ~1.97 MB database.
- Full restore execution (including pre-restore snapshot creation, readiness verification, staged copy, integrity check, and atomic `os.replace`) completes in 461.77 ms at 5,000 rows.
