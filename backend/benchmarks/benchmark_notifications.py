"""Benchmark for Notification retrieval and mark-all-read at 100, 1,000, and 10,000 records."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import get_db_connection, init_db
from services.notification_service import (
    list_student_notifications,
    mark_all_notifications_read,
)


def run_benchmark():
    for count in (100, 1000, 10000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, f"notif_bench_{count}.db")
            init_db(db_path)
            conn = get_db_connection(db_path)
            try:
                rows = [
                    (
                        "bench-stu",
                        "revision_due",
                        f"Revision #{i}",
                        f"Message {i}",
                        "normal",
                        f"dedup-{i}",
                        0,
                        f"2026-12-{(i % 28) + 1:02d}T10:00:00Z",
                    )
                    for i in range(count)
                ]
                conn.executemany(
                    """
                    INSERT INTO notifications (
                        student_id, notification_type, title, message, priority, dedup_key, is_read, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    rows,
                )
                conn.commit()
            finally:
                conn.close()

            t0 = time.perf_counter()
            list_student_notifications(db_path, "bench-stu", unread_only=True, page=1, limit=20)
            list_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            mark_all_notifications_read(db_path, "bench-stu")
            mark_ms = (time.perf_counter() - t1) * 1000.0

            print(f"notifications={count} | list_unread={round(list_ms, 3)}ms | mark_all_read={round(mark_ms, 3)}ms")


if __name__ == "__main__":
    run_benchmark()
