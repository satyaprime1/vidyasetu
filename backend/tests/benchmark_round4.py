"""Reproducible Round 4 benchmark for sync (100/500/1000), progress, recs, quiz attempts, and concurrency."""

import json
import os
import sqlite3
import tempfile
import threading
import time
from app import create_app
from database import db_transaction


def _seed_dataset(db_path):
    with db_transaction(db_path, immediate=True) as conn:
        conn.executemany(
            "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
            "VALUES (?, ?, 'Class 8', ?, 'Content');",
            [(f"R4-{i:03d}", "Science" if i % 2 == 0 else "Mathematics", f"Lesson {i}") for i in range(1, 21)],
        )
        conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Q1');")
        conn.execute(
            "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
            "VALUES (1, 'Q?', ?, 'A');",
            (json.dumps(["A", "B"]),),
        )


def _trace_call(fn):
    sql_count = {"n": 0}
    orig_connect = sqlite3.connect

    def counted_connect(*args, **kwargs):
        c = orig_connect(*args, **kwargs)
        c.set_trace_callback(lambda _s: sql_count.__setitem__("n", sql_count["n"] + 1))
        return c

    sqlite3.connect = counted_connect
    try:
        t0 = time.perf_counter()
        res = fn()
        ms = (time.perf_counter() - t0) * 1000.0
    finally:
        sqlite3.connect = orig_connect
    return res, round(ms, 2), sql_count["n"]


def run_round4_benchmarks():
    sync_results = []
    for size in (100, 500, 1000):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = os.path.join(tmp_dir, f"r4_sync_{size}.db")
            app = create_app(
                config_overrides={
                    "TESTING": True,
                    "DATABASE_PATH": db_path,
                    "MAX_SYNC_BATCH_SIZE": 2000,
                    "RATE_LIMIT_ENABLED": False,
                }
            )
            _seed_dataset(db_path)
            client = app.test_client()
            events = [
                {
                    "event_id": f"r4_{size}_{i}",
                    "event_type": "lesson_progress",
                    "entity_type": "learning_progress",
                    "entity_id": str((i % 20) + 1),
                    "payload": {
                        "lesson_id": (i % 20) + 1,
                        "status": "completed" if i % 2 == 0 else "in_progress",
                        "completion_percent": 100 if i % 2 == 0 else 50,
                    },
                    "client_timestamp": "2026-12-27T04:00:00Z",
                }
                for i in range(size)
            ]

            res, ms, ops = _trace_call(
                lambda: client.post("/api/sync", json={"student_id": "stu_r4", "events": events})
            )
            dup_res, dup_ms, dup_ops = _trace_call(
                lambda: client.post("/api/sync", json={"student_id": "stu_r4", "events": events})
            )
            sync_results.append(
                {
                    "batch_size": size,
                    "status": res.status_code,
                    "applied": len(res.get_json()["applied_event_ids"]),
                    "elapsed_ms": ms,
                    "sql_ops": ops,
                    "response_kb": round(len(res.data) / 1024.0, 2),
                    "dup_skipped": len(dup_res.get_json()["skipped_duplicate_ids"]),
                    "dup_ms": dup_ms,
                    "dup_ops": dup_ops,
                }
            )

    # Large-history progress, recommendations, quiz attempts, and concurrent sync
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = os.path.join(tmp_dir, "r4_ops.db")
        app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": db_path, "RATE_LIMIT_ENABLED": False}
        )
        _seed_dataset(db_path)
        client = app.test_client()
        big_events = [
            {
                "event_id": f"hist_{i}",
                "event_type": "activity",
                "entity_type": "activity",
                "entity_id": "1",
                "payload": {"step": i},
                "client_timestamp": "2026-12-27T04:00:00Z",
            }
            for i in range(500)
        ]
        client.post("/api/sync", json={"student_id": "stu_hist", "events": big_events})
        client.post("/api/quiz/submit", json={"student_id": "stu_hist", "quiz_id": 1, "answers": {"1": "B"}})

        p_res, p_ms, p_ops = _trace_call(lambda: client.get("/api/progress/stu_hist"))
        r_res, r_ms, r_ops = _trace_call(lambda: client.get("/api/recommendations?student_id=stu_hist"))
        q_res, q_ms, q_ops = _trace_call(lambda: client.get("/api/quiz/attempts?student_id=stu_hist"))

        t0 = time.perf_counter()
        conc_ok = []

        def _worker(wid):
            c = app.test_client()
            w_events = [
                {
                    "event_id": f"cw_{wid}_{j}",
                    "event_type": "activity",
                    "entity_type": "activity",
                    "entity_id": "1",
                    "payload": {"w": wid},
                    "client_timestamp": "2026-12-27T04:05:00Z",
                }
                for j in range(50)
            ]
            out = c.post("/api/sync", json={"student_id": f"stu_cw_{wid}", "events": w_events})
            conc_ok.append(out.status_code == 200)

        threads = [threading.Thread(target=_worker, args=(w,)) for w in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        conc_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        endpoint_results = {
            "progress": {"status": p_res.status_code, "ms": p_ms, "sql_ops": p_ops, "kb": round(len(p_res.data) / 1024.0, 2)},
            "recommendations": {"status": r_res.status_code, "ms": r_ms, "sql_ops": r_ops, "kb": round(len(r_res.data) / 1024.0, 2)},
            "quiz_attempts": {"status": q_res.status_code, "ms": q_ms, "sql_ops": q_ops, "kb": round(len(q_res.data) / 1024.0, 2)},
            "concurrent_4x50_sync": {"all_200": all(conc_ok), "ms": conc_ms},
        }

    return {"sync": sync_results, "endpoints": endpoint_results}


if __name__ == "__main__":
    print(json.dumps(run_round4_benchmarks(), indent=2))
