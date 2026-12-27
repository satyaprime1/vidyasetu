"""Benchmark for Round 7 Question Bank, Blueprint Selection & Assessment Analytics."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import get_db_connection, init_db
from services.assessment_analytics_service import get_assessment_analytics
from services.assessment_blueprint_service import select_questions_for_blueprint
from services.assessment_service import create_assessment
from services.question_bank_service import list_questions


def run_benchmark():
    for q_count in (100, 1000, 10000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, f"assess_bench_{q_count}.db")
            init_db(db_path)
            conn = get_db_connection(db_path)
            try:
                rows = [
                    (
                        "Mathematics",
                        f"Topic-{i % 10}",
                        "mcq",
                        ("easy", "medium", "hard")[i % 3],
                        f"Question {i}?",
                        '["A","B","C","D"]',
                        "A",
                        1,
                    )
                    for i in range(q_count)
                ]
                conn.executemany(
                    """
                    INSERT INTO question_bank (
                        subject, topic, question_type, difficulty, question_text,
                        options_json, correct_answer, marks
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    rows,
                )
                conn.commit()
            finally:
                conn.close()

            t0 = time.perf_counter()
            list_questions(db_path, subject="Mathematics", difficulty="hard", page=1, limit=20)
            list_ms = (time.perf_counter() - t0) * 1000.0

            conn = get_db_connection(db_path)
            try:
                t1 = time.perf_counter()
                select_questions_for_blueprint(
                    conn, "Mathematics", {"difficulty_distribution": {"easy": 5, "medium": 5, "hard": 5}}
                )
                bp_ms = (time.perf_counter() - t1) * 1000.0
            finally:
                conn.close()

            created = create_assessment(
                db_path,
                {
                    "title": "Bench Exam",
                    "subject": "Mathematics",
                    "blueprint": {"difficulty_distribution": {"easy": 5, "medium": 5}},
                },
            )
            t2 = time.perf_counter()
            get_assessment_analytics(db_path, created["id"])
            an_ms = (time.perf_counter() - t2) * 1000.0

            print(
                f"questions={q_count} | list_questions={round(list_ms, 3)}ms | "
                f"blueprint_select={round(bp_ms, 3)}ms | analytics={round(an_ms, 3)}ms"
            )


if __name__ == "__main__":
    run_benchmark()
