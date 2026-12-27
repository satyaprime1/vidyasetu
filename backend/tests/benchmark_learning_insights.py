import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import db_transaction, init_db
from services.learning_insights_service import (
    get_student_learning_overview,
    get_student_quiz_and_progress_trends,
    get_student_topic_performance,
    invalidate_insights_cache,
)
from services.learning_risk_service import evaluate_student_learning_risk


def _seed_dataset(db_path: str, activity_count: int):
    init_db(db_path)
    with db_transaction(db_path) as conn:
        for lid, subj in ((1, "Science"), (2, "Mathematics"), (3, "English")):
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (?, ?, ?, 'Class 8', ?, 'Content')",
                (lid, f"SUB-{lid}", subj, f"Lesson {lid}"),
            )
        conn.execute("INSERT INTO quizzes (id, lesson_id, title) VALUES (1, 1, 'Q1')")
        conn.execute(
            "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id) "
            "VALUES ('stu-bench', 1, 'completed', 100, '2026-02-15T10:00:00Z', 'lp-b-1')"
        )
        conn.execute(
            "INSERT INTO quiz_attempts (id, student_id, lesson_id, quiz_id, score, total_questions, attempted_at, sync_event_id) "
            "VALUES (1, 'stu-bench', 1, 1, 8, 10, '2026-02-15T10:00:00Z', 'qa-b-1')"
        )
        rows = [
            (
                f"evt-b-{i}",
                "stu-bench",
                "lesson_viewed",
                "lesson",
                "1",
                "2026-02-15T10:00:00Z",
            )
            for i in range(activity_count)
        ]
        conn.executemany(
            """
            INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, client_timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def run_benchmarks():
    results = []
    for count in (100, 1000, 10000):
        invalidate_insights_cache()
        with tempfile.TemporaryDirectory() as td:
            db_path = os.path.join(td, f"bench_{count}.db")
            _seed_dataset(db_path, count)

            t0 = time.perf_counter()
            ov = get_student_learning_overview(
                db_path, "stu-bench", activity_page=1, activity_limit=20, reference_date="2026-02-15", cache_ttl_seconds=0
            )
            overview_ms = round((time.perf_counter() - t0) * 1000, 2)

            t1 = time.perf_counter()
            get_student_topic_performance(db_path, "stu-bench")
            topics_ms = round((time.perf_counter() - t1) * 1000, 2)

            t2 = time.perf_counter()
            get_student_quiz_and_progress_trends(db_path, "stu-bench", days=30, reference_date="2026-02-15")
            trends_ms = round((time.perf_counter() - t2) * 1000, 2)

            t3 = time.perf_counter()
            evaluate_student_learning_risk(db_path, "stu-bench", reference_date="2026-02-15")
            risk_ms = round((time.perf_counter() - t3) * 1000, 2)

            results.append(
                {
                    "activity_rows": count,
                    "overview_ms": overview_ms,
                    "topics_ms": topics_ms,
                    "trends_ms": trends_ms,
                    "risk_ms": risk_ms,
                    "returned_events_total": ov["activity_summary"]["total_events"],
                }
            )
    return results


if __name__ == "__main__":
    for row in run_benchmarks():
        print(row)
