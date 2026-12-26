"""Reproducible benchmark for Student Data Backup Export, Validation, and Restore."""

import json
import os
import tempfile
import time
import tracemalloc
from app import create_app
from database import db_transaction
from services.backup_service import export_student_backup
from services.restore_service import restore_student_backup, validate_backup_bundle


def run_backup_benchmark(sizes=(100, 1000, 10000)):
    results = []
    for size in sizes:
        with tempfile.TemporaryDirectory() as tmp_dir:
            src_db = os.path.join(tmp_dir, f"src_{size}.db")
            dst_db = os.path.join(tmp_dir, f"dst_{size}.db")
            create_app(config_overrides={"TESTING": True, "DATABASE_PATH": src_db})
            create_app(config_overrides={"TESTING": True, "DATABASE_PATH": dst_db})

            with db_transaction(src_db, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
                )
                conn.executemany(
                    "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status) "
                    "VALUES (?, 'stu_bench', 'activity', 'activity', '1', '{\"step\":1}', '2026-12-27T01:00:00Z', 'synced');",
                    [(f"bkp_evt_{i}",) for i in range(size)],
                )
            with db_transaction(dst_db, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
                )

            tracemalloc.start()
            t0 = time.perf_counter()
            bundle = export_student_backup(src_db, "stu_bench", record_history=True)
            export_ms = (time.perf_counter() - t0) * 1000.0
            _, export_peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            serialized_kb = len(json.dumps(bundle, ensure_ascii=False).encode("utf-8")) / 1024.0

            t1 = time.perf_counter()
            validate_backup_bundle(bundle, expected_student_id="stu_bench")
            validate_ms = (time.perf_counter() - t1) * 1000.0

            tracemalloc.start()
            t2 = time.perf_counter()
            restore_res = restore_student_backup(dst_db, bundle, expected_student_id="stu_bench")
            restore_ms = (time.perf_counter() - t2) * 1000.0
            _, restore_peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            results.append(
                {
                    "records": size,
                    "export_ms": round(export_ms, 2),
                    "validate_ms": round(validate_ms, 2),
                    "restore_ms": round(restore_ms, 2),
                    "imported": restore_res["counts"]["imported"],
                    "backup_kb": round(serialized_kb, 2),
                    "export_peak_kb": round(export_peak / 1024.0, 1),
                    "restore_peak_kb": round(restore_peak / 1024.0, 1),
                }
            )
    return results


if __name__ == "__main__":
    for row in run_backup_benchmark():
        print(row)
