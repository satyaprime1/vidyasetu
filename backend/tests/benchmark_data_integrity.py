"""Reproducible performance benchmark for the Learning Data Integrity Audit Engine."""

import os
import tempfile
import time
from app import create_app
from database import db_transaction
from services.data_integrity import run_integrity_audit


def run_integrity_benchmark(sizes=(100, 1000, 10000)):
    results = []
    for size in sizes:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = os.path.join(tmp_dir, f"int_bench_{size}.db")
            create_app(config_overrides={"TESTING": True, "DATABASE_PATH": db_path})
            with db_transaction(db_path, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
                )
                conn.executemany(
                    """
                    INSERT INTO activity_events (
                        event_id, student_id, event_type, entity_type, entity_id,
                        payload_json, payload_hash, client_timestamp, sync_status,
                        lifecycle_state, processing_attempts, processed_at
                    )
                    VALUES (?, 'stu_b', 'activity', 'activity', '1', '{}', 'abc123', '2026-12-27T04:00:00Z', 'synced', 'processed', 1, '2026-12-27T04:00:00Z');
                    """,
                    [(f"ib_{i}",) for i in range(size)],
                )

            t0 = time.perf_counter()
            report = run_integrity_audit(db_path, persist=True)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            results.append(
                {
                    "activity_records": size,
                    "total_records_checked": report["total_records_checked"],
                    "overall_status": report["overall_status"],
                    "audit_ms": round(elapsed_ms, 2),
                }
            )
    return results


if __name__ == "__main__":
    for row in run_integrity_benchmark():
        print(row)
