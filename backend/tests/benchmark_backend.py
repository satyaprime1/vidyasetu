"""Reproducible benchmark for progress, recommendations, quiz submit, and sync."""

import json
import os
import sqlite3
import tempfile
import time
from app import create_app
from database import get_db_connection


def _seed_benchmark_dataset(db_path):
    conn = get_db_connection(db_path)
    try:
        with conn:
            conn.executemany(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES (?, ?, 'Class 8', ?, 'Content');",
                [
                    (f"L-{i:03d}", "Science" if i % 2 == 0 else "Mathematics", f"Lesson {i}")
                    for i in range(1, 51)
                ],
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Q1');")
            conn.executemany(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, ?, ?, 'A');",
                [(f"Question {q}?", json.dumps(["A", "B", "C"])) for q in range(1, 6)],
            )
            # Seed 300 activity events & 40 progress rows & 30 quiz attempts for stu_bench
            conn.executemany(
                "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status) "
                "VALUES (?, 'stu_bench', 'activity', 'activity', '1', '{}', ?, 'synced');",
                [(f"seed_evt_{i}", f"2026-12-26T{10 + (i % 12):02d}:{i % 60:02d}:00Z") for i in range(300)],
            )
            conn.executemany(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id) "
                "VALUES ('stu_bench', ?, ?, ?, '2026-12-26T12:00:00Z', ?);",
                [
                    (i, "completed" if i <= 20 else "in_progress", 100 if i <= 20 else 40, f"seed_p_{i}")
                    for i in range(1, 41)
                ],
            )
            conn.executemany(
                "INSERT INTO quiz_attempts (student_id, lesson_id, quiz_id, score, total_questions, sync_event_id, attempted_at) "
                "VALUES ('stu_bench', ?, 1, ?, 5, ?, ?);",
                [
                    ((i % 10) + 1, i % 6, f"seed_qa_{i}", f"2026-12-26T{10 + (i % 12):02d}:00:00Z")
                    for i in range(30)
                ],
            )
    finally:
        conn.close()


def _measure(client, method, url, json_body=None, iterations=5):
    sql_count = {"n": 0}
    orig_connect = sqlite3.connect

    def counted_connect(*args, **kwargs):
        c = orig_connect(*args, **kwargs)
        c.set_trace_callback(lambda _s: sql_count.__setitem__("n", sql_count["n"] + 1))
        return c

    sqlite3.connect = counted_connect
    try:
        t0 = time.perf_counter()
        last_res = None
        for _ in range(iterations):
            if method == "GET":
                last_res = client.get(url)
            else:
                last_res = client.post(url, json=json_body)
        elapsed_ms = ((time.perf_counter() - t0) * 1000.0) / iterations
        avg_ops = round(sql_count["n"] / iterations, 1)
    finally:
        sqlite3.connect = orig_connect

    return {
        "status": last_res.status_code,
        "avg_ms": round(elapsed_ms, 2),
        "avg_sql_ops": avg_ops,
        "bytes": len(last_res.data),
    }


def run_all_benchmarks():
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = os.path.join(tmp_dir, "bench_31.db")
        app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": db_path,
                "RATE_LIMIT_ENABLED": False,
            }
        )
        _seed_benchmark_dataset(db_path)
        client = app.test_client()

        progress_m = _measure(client, "GET", "/api/progress/stu_bench")
        recs_m = _measure(client, "GET", "/api/recommendations?student_id=stu_bench")
        quiz_m = _measure(
            client,
            "POST",
            "/api/quiz/submit",
            json_body={
                "student_id": "stu_bench",
                "quiz_id": 1,
                "answers": {"1": "A", "2": "B", "3": "A", "4": "C", "5": "A"},
            },
            iterations=3,
        )
        sync_events = [
            {
                "event_id": f"bench_sync_{i}",
                "event_type": "activity",
                "entity_type": "activity",
                "entity_id": "1",
                "payload": {"i": i},
                "client_timestamp": "2026-12-27T01:00:00Z",
            }
            for i in range(200)
        ]
        sync_m = _measure(
            client,
            "POST",
            "/api/sync",
            json_body={"student_id": "stu_bench", "events": sync_events},
            iterations=1,
        )
        return {
            "progress": progress_m,
            "recommendations": recs_m,
            "quiz_submit": quiz_m,
            "sync_200": sync_m,
        }


if __name__ == "__main__":
    print(run_all_benchmarks())
