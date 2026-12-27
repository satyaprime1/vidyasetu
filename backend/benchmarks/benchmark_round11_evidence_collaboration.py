"""Benchmark for Round 11 Unified Learning Evidence & Collaboration Backend."""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app
from config import Config
from database import init_db
from services.collaboration_service import create_learning_group, create_socratic_discussion, post_discussion_message
from services.competency_passport_service import get_student_skill_passport, record_competency_evidence
from services.unified_evidence_service import query_unified_learning_evidence


def run_benchmark() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "bench_round11.db")
        prev_db = Config.DATABASE_PATH
        Config.DATABASE_PATH = db_path
        try:
            app = create_app(
                config_overrides={"TESTING": True, "DATABASE_PATH": db_path, "AUTH_REQUIRED": False}
            )
            init_db(db_path)
            with app.app_context():
                t0 = time.perf_counter()
                for idx in range(30):
                    record_competency_evidence(
                        "bench-stu-1",
                        {
                            "competency_code": f"COMP.{idx:03d}",
                            "competency_name": f"Competency {idx}",
                            "source_module": "quiz",
                            "source_record_id": f"rec-{idx}",
                            "verification_status": "verified",
                        },
                    )
                t_comp = (time.perf_counter() - t0) * 1000.0

                grp = create_learning_group("bench-stu-1", {"name": "Bench Group"})
                disc = create_socratic_discussion("bench-stu-1", {"title": "Bench Discussion", "group_id": grp["id"]})
                for idx in range(20):
                    post_discussion_message(disc["id"], "bench-stu-1", {"content": f"Message {idx}"})

                t1 = time.perf_counter()
                ev = query_unified_learning_evidence("bench-stu-1", db_path=db_path, page=1, limit=50)
                t_ev = (time.perf_counter() - t1) * 1000.0

                t2 = time.perf_counter()
                passport = get_student_skill_passport("bench-stu-1")
                t_pass = (time.perf_counter() - t2) * 1000.0

                print(
                    f"Round 11 Benchmark: recorded_30_competencies={t_comp:.2f}ms "
                    f"unified_evidence_query={t_ev:.2f}ms (total={ev['pagination']['total_records']}) "
                    f"skill_passport={t_pass:.2f}ms (v={passport['version']})"
                )
        finally:
            Config.DATABASE_PATH = prev_db


if __name__ == "__main__":
    run_benchmark()
