"""Benchmark for Round 9 Integration Health Summary and Governance Dry-Run Preview."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import get_db_connection, init_db
from services.data_governance_service import preview_student_data_governance
from services.integration_health_service import get_integration_health_summary


def run_benchmark():
    for count in (100, 1000, 10000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, f"r9_bench_{count}.db")
            init_db(db_path)
            conn = get_db_connection(db_path)
            try:
                ev_rows = [
                    (
                        f"r9-ev-{i}",
                        "gemini_studio",
                        "generate_notes",
                        "success" if i % 10 != 0 else "timeout",
                        100.0 + (i % 50),
                        1 if i % 10 != 0 else 0,
                    )
                    for i in range(count)
                ]
                conn.executemany(
                    """
                    INSERT INTO integration_events (
                        event_id, provider_name, operation, status, latency_ms, is_resolved
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    ev_rows,
                )
                conn.commit()
            finally:
                conn.close()

            t0 = time.perf_counter()
            get_integration_health_summary(db_path)
            health_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            preview_student_data_governance(db_path, "bench-stu", reference_date="2026-12-27")
            gov_ms = (time.perf_counter() - t1) * 1000.0

            print(f"events={count} | health_summary={round(health_ms, 3)}ms | governance_preview={round(gov_ms, 3)}ms")


if __name__ == "__main__":
    run_benchmark()
