"""Benchmark for Round 7 Unified Learner Evidence Service at 100, 1,000, and 10,000 records."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import get_db_connection, init_db
from services.learner_evidence_service import (
    get_learner_evidence_by_topic,
    get_learner_evidence_summary,
    query_learner_evidence,
)


def seed_records(db_path, total_records):
    conn = get_db_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
            VALUES
                (1, 'BENCH-1', 'Mathematics', 'Class 8', 'Algebra', 'Content'),
                (2, 'BENCH-2', 'Science', 'Class 8', 'Optics', 'Content')
            """
        )
        rows = []
        for idx in range(total_records):
            lesson_id = 1 if idx % 2 == 0 else 2
            rows.append(
                (
                    f"bench-ev-{idx}",
                    "bench-student",
                    "lesson_viewed",
                    "lesson",
                    str(lesson_id),
                    f"2026-12-{(idx % 28) + 1:02d}T{(idx % 24):02d}:00:00Z",
                    "synced",
                )
            )
        conn.executemany(
            """
            INSERT INTO activity_events (
                event_id, student_id, event_type, entity_type, entity_id, client_timestamp, sync_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def run_benchmark():
    results = []
    for count in (100, 1000, 10000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, f"bench_{count}.db")
            init_db(db_path)
            seed_records(db_path, count)

            t0 = time.perf_counter()
            paged = query_learner_evidence(db_path, "bench-student", page=1, limit=20)
            query_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            summary = get_learner_evidence_summary(db_path, "bench-student", include_recommendations=False)
            summary_ms = (time.perf_counter() - t1) * 1000.0

            t2 = time.perf_counter()
            topics = get_learner_evidence_by_topic(db_path, "bench-student")
            topics_ms = (time.perf_counter() - t2) * 1000.0

            results.append(
                {
                    "records": count,
                    "returned": len(paged["evidence"]),
                    "summary_total": summary["total_evidence_count"],
                    "topics": topics["topic_count"],
                    "query_ms": round(query_ms, 3),
                    "summary_ms": round(summary_ms, 3),
                    "topics_ms": round(topics_ms, 3),
                }
            )
    for row in results:
        print(
            f"records={row['records']} | query={row['query_ms']}ms | "
            f"summary={row['summary_ms']}ms | topics={row['topics_ms']}ms | "
            f"returned={row['returned']} | total={row['summary_total']}"
        )


if __name__ == "__main__":
    run_benchmark()
