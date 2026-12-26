"""Reproducible performance benchmark for POST /api/sync and SQLite operations."""

import os
import sqlite3
import tempfile
import time
import tracemalloc
from app import create_app
from database import get_db_connection


def _build_events(count, prefix="evt", duplicate_ratio=0.0):
    events = []
    unique_count = int(count * (1.0 - duplicate_ratio))
    for i in range(count):
        eid_idx = i if i < unique_count else (i % max(unique_count, 1))
        events.append(
            {
                "event_id": f"{prefix}_{eid_idx}",
                "event_type": "lesson_progress",
                "entity_type": "learning_progress",
                "entity_id": str((i % 5) + 1),
                "payload": {
                    "lesson_id": (i % 5) + 1,
                    "status": "in_progress" if i % 2 == 0 else "completed",
                    "completion_percent": (i % 100) + 1,
                },
                "client_timestamp": "2026-12-26T10:00:00Z",
            }
        )
    return events


def _seed_lessons(db_path):
    conn = get_db_connection(db_path)
    try:
        with conn:
            for i in range(1, 6):
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES (?, 'Science', 'Class 8', ?, 'Content');",
                    (f"SCI-8-0{i}", f"Lesson {i}"),
                )
    finally:
        conn.close()


def run_benchmark(batch_sizes=(100, 500, 1000)):
    results = []
    for size in batch_sizes:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = os.path.join(tmp_dir, f"bench_{size}.db")
            app = create_app(
                config_overrides={
                    "TESTING": True,
                    "DATABASE_PATH": db_path,
                    "MAX_SYNC_BATCH_SIZE": 2000,
                }
            )
            _seed_lessons(db_path)
            client = app.test_client()
            events = _build_events(size, prefix=f"b{size}")

            # Measure SQL operations on a separate trace pass or monkeypatch
            sql_count = {"n": 0}
            orig_connect = sqlite3.connect

            def counted_connect(*args, **kwargs):
                c = orig_connect(*args, **kwargs)
                c.set_trace_callback(lambda _sql: sql_count.__setitem__("n", sql_count["n"] + 1))
                return c

            sqlite3.connect = counted_connect
            try:
                tracemalloc.start()
                t0 = time.perf_counter()
                res = client.post(
                    "/api/sync",
                    json={"student_id": "bench_stu", "events": events},
                )
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                _, peak_bytes = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                first_ops = sql_count["n"]

                # Duplicate batch pass
                sql_count["n"] = 0
                t1 = time.perf_counter()
                dup_res = client.post(
                    "/api/sync",
                    json={"student_id": "bench_stu", "events": events},
                )
                dup_ms = (time.perf_counter() - t1) * 1000.0
                dup_ops = sql_count["n"]
            finally:
                sqlite3.connect = orig_connect

            results.append(
                {
                    "batch_size": size,
                    "status_code": res.status_code,
                    "applied_count": len(res.get_json().get("applied_event_ids", [])),
                    "elapsed_ms": round(elapsed_ms, 2),
                    "sql_ops": first_ops,
                    "peak_kb": round(peak_bytes / 1024.0, 1),
                    "dup_status_code": dup_res.status_code,
                    "dup_skipped_count": len(dup_res.get_json().get("skipped_duplicate_ids", [])),
                    "dup_elapsed_ms": round(dup_ms, 2),
                    "dup_sql_ops": dup_ops,
                }
            )
    return results


if __name__ == "__main__":
    for row in run_benchmark():
        print(row)
