"""Reproducible benchmark comparing initial full vs incremental lesson sync."""

import os
import sqlite3
import tempfile
import time
from app import create_app
from database import get_db_connection


def _seed_lessons(db_path, count):
    conn = get_db_connection(db_path)
    try:
        with conn:
            conn.executemany(
                """
                INSERT INTO lessons (
                    lesson_code, subject, grade, title, telugu_title, summary, content_en, content_te
                )
                VALUES (?, 'Science', 'Class 8', ?, ?, ?, ?, ?);
                """,
                [
                    (
                        f"SCI-8-{i:04d}",
                        f"Lesson {i}: Concept Overview",
                        f"పాఠం {i}",
                        f"Summary for lesson {i}.",
                        f"Detailed English explanation for Class 8 lesson {i}. " * 4,
                        f"వివరణాత్మక తెలుగు పాఠం {i}. " * 3,
                    )
                    for i in range(1, count + 1)
                ],
            )
    finally:
        conn.close()


def run_lesson_sync_benchmark(catalog_sizes=(100, 500, 1000), delta_changes=5):
    results = []
    for size in catalog_sizes:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = os.path.join(tmp_dir, f"lesson_sync_bench_{size}.db")
            app = create_app(
                config_overrides={
                    "TESTING": True,
                    "DATABASE_PATH": db_path,
                    "DEFAULT_LESSON_SYNC_LIMIT": 500,
                    "MAX_LESSON_SYNC_LIMIT": 1000,
                }
            )
            _seed_lessons(db_path, size)
            client = app.test_client()

            sql_count = {"n": 0}
            orig_connect = sqlite3.connect

            def counted_connect(*args, **kwargs):
                c = orig_connect(*args, **kwargs)
                c.set_trace_callback(lambda _s: sql_count.__setitem__("n", sql_count["n"] + 1))
                return c

            sqlite3.connect = counted_connect
            try:
                # 1. Initial full sync (paginated in batches of 500)
                sql_count["n"] = 0
                t0 = time.perf_counter()
                cursor = 0
                full_bytes = 0
                full_changes = 0
                while True:
                    res = client.get(f"/api/sync/lessons/changes?since_version={cursor}&limit=500")
                    full_bytes += len(res.data)
                    body = res.get_json()
                    full_changes += len(body["changes"])
                    cursor = body["next_cursor"]
                    if not body["has_more"]:
                        break
                full_ms = (time.perf_counter() - t0) * 1000.0
                full_sql_ops = sql_count["n"]
            finally:
                sqlite3.connect = orig_connect

            # Apply a small delta (update 4 lessons, delete 1 lesson)
            conn = get_db_connection(db_path)
            try:
                with conn:
                    for lid in range(1, delta_changes):
                        conn.execute(
                            "UPDATE lessons SET content_en = content_en || ' [revised]', version = version + 1 WHERE id = ?;",
                            (lid,),
                        )
                    conn.execute("DELETE FROM lessons WHERE id = ?;", (delta_changes,))
            finally:
                conn.close()

            sqlite3.connect = counted_connect
            try:
                # 2. Incremental sync after small delta
                sql_count["n"] = 0
                t1 = time.perf_counter()
                inc_res = client.get(f"/api/sync/lessons/changes?since_version={cursor}&limit=500")
                inc_ms = (time.perf_counter() - t1) * 1000.0
                inc_sql_ops = sql_count["n"]
                inc_bytes = len(inc_res.data)
                inc_changes = len(inc_res.get_json()["changes"])
            finally:
                sqlite3.connect = orig_connect

            results.append(
                {
                    "catalog_size": size,
                    "full_changes": full_changes,
                    "full_ms": round(full_ms, 2),
                    "full_sql_ops": full_sql_ops,
                    "full_kb": round(full_bytes / 1024.0, 2),
                    "inc_changes": inc_changes,
                    "inc_ms": round(inc_ms, 2),
                    "inc_sql_ops": inc_sql_ops,
                    "inc_kb": round(inc_bytes / 1024.0, 2),
                }
            )
    return results


if __name__ == "__main__":
    for row in run_lesson_sync_benchmark():
        print(row)
