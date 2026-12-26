# Round 4 Backend Performance Optimization Report

**Benchmark Script:** `backend/tests/benchmark_round4.py`  
**Environment:** Python 3.13.14, Flask test client, SQLite WAL mode (`synchronous=NORMAL`, `busy_timeout=5000`, `cache_size=-16000`).

## Measured Sync Performance (With Round 4 Per-Event Lifecycle & Acknowledgements)
| Batch Size | Elapsed Time | SQLite Ops | Response Size | Duplicate Batch Time | Duplicate SQLite Ops |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 100 events | 53.31 ms | 210 | 19.05 KB | 32.23 ms | 8 |
| 500 events | 87.78 ms | 1,010 | 95.61 KB | 24.31 ms | 8 |
| 1,000 events | 106.81 ms | 2,011 | 193.27 KB | 37.15 ms | 9 |

*Note:* Compared to the original Round 2 baseline (1,000 events in `6,543.86 ms` / `6,001 SQL ops`), Round 4 processes 1,000 events in **`106.81 ms`** (`2,011 SQL ops`) even while computing SHA-256 `payload_hash` and returning full per-event `event_results` acknowledgements.

## Large-History Endpoint Benchmarks (500 Events Seeded)
| Operation | Status | Latency | SQLite Ops | Response Size |
| :--- | :--- | :--- | :--- | :--- |
| `GET /api/progress/stu_hist` | 200 | 14.77 ms | 10 | 8.40 KB |
| `GET /api/recommendations?student_id=stu_hist` | 200 | 10.03 ms | 9 | 4.28 KB |
| `GET /api/quiz/attempts?student_id=stu_hist` | 200 | 8.79 ms | 6 | 0.34 KB |
| 4-Thread Concurrent Sync (`4 x 50` events) | 200 (all) | 97.37 ms | — | — |
