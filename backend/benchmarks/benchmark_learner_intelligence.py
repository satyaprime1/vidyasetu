"""Benchmark for Round 7 Timeline and Reporting Services at 100, 1,000, and 10,000 records."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.benchmark_learner_evidence import seed_records
from database import init_db
from services.learner_reporting_service import build_learner_activity_report
from services.learner_timeline_service import (
    build_learner_timeline,
    compare_learner_progress_periods,
    get_learner_progress_summary,
    get_topic_learning_history,
)


def run_benchmark():
    for count in (100, 1000, 10000):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, f"intel_bench_{count}.db")
            init_db(db_path)
            seed_records(db_path, count)

            t0 = time.perf_counter()
            build_learner_timeline(db_path, "bench-student", page=1, limit=20)
            tl_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            get_learner_progress_summary(db_path, "bench-student", include_recommendations=False)
            sum_ms = (time.perf_counter() - t1) * 1000.0

            t2 = time.perf_counter()
            get_topic_learning_history(db_path, "bench-student")
            topic_ms = (time.perf_counter() - t2) * 1000.0

            t3 = time.perf_counter()
            compare_learner_progress_periods(
                db_path, "bench-student", start_date="2026-12-15", end_date="2026-12-28"
            )
            comp_ms = (time.perf_counter() - t3) * 1000.0

            t4 = time.perf_counter()
            build_learner_activity_report(db_path, "bench-student", page=1, limit=50)
            rep_ms = (time.perf_counter() - t4) * 1000.0

            print(
                f"records={count} | timeline={round(tl_ms, 3)}ms | "
                f"summary={round(sum_ms, 3)}ms | topic_history={round(topic_ms, 3)}ms | "
                f"comparison={round(comp_ms, 3)}ms | activity_report={round(rep_ms, 3)}ms"
            )


if __name__ == "__main__":
    run_benchmark()
