"""Benchmark for Round 10 Unified Learning Journey Management Infrastructure."""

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
from database import db_transaction, init_db
from services.ai_decision_intervention_service import get_orchestrator_learner_state
from services.learning_journey_service import (
    create_learning_journey,
    list_journey_activities,
)


def run_benchmark() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "bench_round10.db")
        prev_db = Config.DATABASE_PATH
        Config.DATABASE_PATH = db_path
        try:
            app = create_app(
                config_overrides={"TESTING": True, "DATABASE_PATH": db_path, "AUTH_REQUIRED": False}
            )
            init_db(db_path)

            with app.app_context():
                t0 = time.perf_counter()
                journey_ids = []
                for idx in range(25):
                    journey, _ = create_learning_journey(
                        "bench-stu-1",
                        {
                            "title": f"Benchmark Journey {idx}",
                            "activities": [
                                {"activity_type": "lesson_reading", "title": f"Read {idx}", "sequence_number": 1},
                                {"activity_type": "practice_quiz", "title": f"Quiz {idx}", "sequence_number": 2},
                            ],
                        },
                    )
                    journey_ids.append(journey["id"])
                t_create = (time.perf_counter() - t0) * 1000.0

                t1 = time.perf_counter()
                for jid in journey_ids:
                    list_journey_activities(jid, student_id="bench-stu-1")
                t_list = (time.perf_counter() - t1) * 1000.0

                t2 = time.perf_counter()
                state = get_orchestrator_learner_state("bench-stu-1")
                t_state = (time.perf_counter() - t2) * 1000.0

                print(
                    f"Round 10 Benchmark: created_25_journeys={t_create:.2f}ms "
                    f"listed_25_activities={t_list:.2f}ms "
                    f"learner_state={t_state:.2f}ms "
                    f"journeys_count={len(state['learning_journeys'])}"
                )
        finally:
            Config.DATABASE_PATH = prev_db


if __name__ == "__main__":
    run_benchmark()
