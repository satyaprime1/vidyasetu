import os
import tempfile
import time
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.learning_insights_service import (
    get_student_learning_overview,
    invalidate_insights_cache,
)
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestLearningInsightsPerformance(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        invalidate_insights_cache()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "perf.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-perf", role="student")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Force', 'Body')"
            )
            rows = [
                (
                    f"evt-p-{i}",
                    "stu-perf",
                    "lesson_viewed",
                    "lesson",
                    "1",
                    "2026-02-15T10:00:00Z",
                )
                for i in range(1000)
            ]
            conn.executemany(
                "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, client_timestamp) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )

    def tearDown(self):
        invalidate_insights_cache()
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_large_activity_pagination_and_cache_invalidation_on_progress_write(self):
        t0 = time.perf_counter()
        ov1 = get_student_learning_overview(
            self.db_path, "stu-perf", activity_page=2, activity_limit=50, reference_date="2026-02-15"
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        self.assertLess(elapsed_ms, 500.0)
        self.assertEqual(len(ov1["recent_activity"]["items"]), 50)
        self.assertEqual(ov1["lesson_summary"]["completed_lessons"], 0)

        # Writing progress must invalidate cached overview immediately
        p_res = self.client.post(
            "/api/progress",
            json={"lesson_id": 1, "status": "completed", "activity_timestamp": "2026-02-15T12:00:00Z"},
            headers=self.stu["headers"],
        )
        self.assertEqual(p_res.status_code, 200)

        ov2 = get_student_learning_overview(
            self.db_path, "stu-perf", activity_page=2, activity_limit=50, reference_date="2026-02-15"
        )
        self.assertEqual(ov2["lesson_summary"]["completed_lessons"], 1)


if __name__ == "__main__":
    unittest.main()
