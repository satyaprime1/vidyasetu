import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import db_session, db_transaction, init_db
from services.sync_batch_service import (
    get_sync_operational_diagnostics,
    list_student_sync_batches,
)


def _seed_batches(db_path: str, count: int):
    init_db(db_path)
    with db_transaction(db_path) as conn:
        rows = [
            (
                f"batch_{i}",
                "stu-bench",
                f"cli_{i}",
                10,
                9,
                1,
                0,
                0,
                "success",
                12.5,
                f"req_{i}",
                f"2026-02-15T10:{(i // 60) % 60:02d}:{i % 60:02d}+00:00",
            )
            for i in range(count)
        ]
        conn.executemany(
            """
            INSERT INTO sync_batches (
                batch_id, student_id, client_batch_id, total_events,
                applied_count, duplicate_count, conflict_count, rejected_count,
                overall_status, duration_ms, request_id, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )


def run_benchmarks():
    results = []
    for count in (100, 1000, 10000):
        with tempfile.TemporaryDirectory() as td:
            db_path = os.path.join(td, f"bench_batches_{count}.db")
            _seed_batches(db_path, count)
            with db_session(db_path) as conn:
                t0 = time.perf_counter()
                listed = list_student_sync_batches(conn, "stu-bench", page=1, limit=20)
                list_ms = round((time.perf_counter() - t0) * 1000, 3)

                t1 = time.perf_counter()
                diag = get_sync_operational_diagnostics(conn)
                diag_ms = round((time.perf_counter() - t1) * 1000, 3)

            results.append(
                {
                    "batches": count,
                    "list_paginated_ms": list_ms,
                    "diagnostics_ms": diag_ms,
                    "total_batches": listed["total_batches"],
                    "diag_total": diag["batches"]["total_batches"],
                }
            )
    return results


if __name__ == "__main__":
    for r in run_benchmarks():
        print(r)
