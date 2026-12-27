"""Benchmark for Multimodal Package Listing, Manifest Generation & Incremental Sync."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import get_db_connection, init_db
from services.multimodal_offline_service import (
    build_package_manifest,
    get_incremental_package_updates,
)
from services.multimodal_package_service import list_multimodal_packages


def run_benchmark():
    for count in (100, 1000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, f"mm_bench_{count}.db")
            init_db(db_path)
            conn = get_db_connection(db_path)
            try:
                conn.execute(
                    "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) VALUES (1, 'L1', 'Science', 'Class 8', 'Title', 'Body');"
                )
                rows = [
                    (
                        f"PKG-{i}",
                        1,
                        1,
                        f"Notes {i}",
                        "published",
                        "validated",
                        f"{i:064x}",
                    )
                    for i in range(count)
                ]
                conn.executemany(
                    """
                    INSERT INTO multimodal_packages (
                        package_code, lesson_id, version, simplified_notes,
                        availability_status, validation_status, manifest_checksum
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    rows,
                )
                conn.commit()
            finally:
                conn.close()

            t0 = time.perf_counter()
            list_multimodal_packages(db_path, lesson_id=1, page=1, limit=20)
            list_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            build_package_manifest(db_path, 1)
            manifest_ms = (time.perf_counter() - t1) * 1000.0

            t2 = time.perf_counter()
            get_incremental_package_updates(db_path, since_id=max(0, count - 20), since_version=1)
            inc_ms = (time.perf_counter() - t2) * 1000.0

            print(
                f"packages={count} | list={round(list_ms, 3)}ms | "
                f"manifest={round(manifest_ms, 3)}ms | incremental_sync={round(inc_ms, 3)}ms"
            )


if __name__ == "__main__":
    run_benchmark()
