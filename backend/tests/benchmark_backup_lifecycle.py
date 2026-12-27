import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import db_transaction, init_db
from services.disaster_recovery_service import execute_disaster_restore, verify_restore_readiness
from services.managed_backup_service import create_managed_backup, verify_managed_backup


def _seed_rows(db_path: str, count: int) -> None:
    init_db(db_path)
    with db_transaction(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO lessons (id, lesson_code, subject, grade, title, content_en)
            VALUES (1, 'SCI-8-BENCH', 'Science', 'Class 8', 'Benchmark Lesson', 'Body')
            """
        )
        rows = [
            (
                f"evt-bench-{i}",
                "stu-bench",
                "lesson_viewed",
                "lesson",
                "1",
                "{}",
                "2026-01-01T00:00:00Z",
                "synced",
            )
            for i in range(count)
        ]
        conn.executemany(
            """
            INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def run_benchmarks():
    results = []
    for row_count in (100, 1000, 5000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "bench.db")
            backup_dir = os.path.join(tmpdir, "backups")
            _seed_rows(db_path, row_count)

            t0 = time.perf_counter()
            created = create_managed_backup(db_path, backup_dir=backup_dir)
            create_ms = (time.perf_counter() - t0) * 1000

            t1 = time.perf_counter()
            verified = verify_managed_backup(db_path, created["backup_id"], backup_dir=backup_dir)
            verify_ms = (time.perf_counter() - t1) * 1000

            t2 = time.perf_counter()
            readiness = verify_restore_readiness(db_path, created["backup_id"], backup_dir=backup_dir)
            check_ms = (time.perf_counter() - t2) * 1000

            t3 = time.perf_counter()
            restored = execute_disaster_restore(
                db_path, created["backup_id"], backup_dir=backup_dir, confirm=True
            )
            restore_ms = (time.perf_counter() - t3) * 1000

            results.append(
                {
                    "rows": row_count,
                    "backup_size_bytes": created["file_size_bytes"],
                    "create_ms": round(create_ms, 2),
                    "verify_ms": round(verify_ms, 2),
                    "restore_check_ms": round(check_ms, 2),
                    "restore_ms": round(restore_ms, 2),
                    "valid": verified["valid"] and readiness["ready"] and restored["status"] == "restored",
                }
            )
    return results


if __name__ == "__main__":
    for entry in run_benchmarks():
        print(entry)
