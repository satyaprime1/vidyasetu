"""Reproducible benchmark for Cross-Device Student Data Export & Import."""

import json
import os
import tempfile
import time
import tracemalloc
from app import create_app
from database import db_transaction
from services.student_data_export import (
    compute_portability_checksum,
    export_student_portability_package,
)
from services.student_data_import import (
    import_student_portability_package,
    validate_portability_package,
)


def run_portability_benchmark(sizes=(100, 1000, 10000)):
    results = []
    for size in sizes:
        with tempfile.TemporaryDirectory() as tmp_dir:
            src_db = os.path.join(tmp_dir, f"port_src_{size}.db")
            dst_db = os.path.join(tmp_dir, f"port_dst_{size}.db")
            create_app(config_overrides={"TESTING": True, "DATABASE_PATH": src_db})
            create_app(config_overrides={"TESTING": True, "DATABASE_PATH": dst_db})

            with db_transaction(src_db, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
                )
                conn.executemany(
                    "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status, lifecycle_state) "
                    "VALUES (?, 'stu_port', 'activity', 'activity', '1', '{\"step\":1}', '2026-12-27T05:00:00Z', 'synced', 'processed');",
                    [(f"p_evt_{i}",) for i in range(size)],
                )
            with db_transaction(dst_db, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
                )

            tracemalloc.start()
            t0 = time.perf_counter()
            pkg = export_student_portability_package(src_db, "stu_port")
            export_ms = (time.perf_counter() - t0) * 1000.0
            _, export_peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            t_cs = time.perf_counter()
            compute_portability_checksum(
                pkg["format_version"], pkg["schema_version"], pkg["student_id"], pkg["data"]
            )
            checksum_ms = (time.perf_counter() - t_cs) * 1000.0

            pkg_kb = len(json.dumps(pkg, ensure_ascii=False).encode("utf-8")) / 1024.0

            t_val = time.perf_counter()
            validate_portability_package(pkg, target_student_id="stu_port")
            validate_ms = (time.perf_counter() - t_val) * 1000.0

            tracemalloc.start()
            t_imp = time.perf_counter()
            imp_res = import_student_portability_package(dst_db, pkg, apply=True)
            import_ms = (time.perf_counter() - t_imp) * 1000.0
            _, import_peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            results.append(
                {
                    "records": size,
                    "export_ms": round(export_ms, 2),
                    "checksum_ms": round(checksum_ms, 2),
                    "validate_ms": round(validate_ms, 2),
                    "import_ms": round(import_ms, 2),
                    "imported": imp_res["counts"]["imported"],
                    "package_kb": round(pkg_kb, 2),
                    "export_peak_kb": round(export_peak / 1024.0, 1),
                    "import_peak_kb": round(import_peak / 1024.0, 1),
                }
            )
    return results


if __name__ == "__main__":
    for row in run_portability_benchmark():
        print(row)
