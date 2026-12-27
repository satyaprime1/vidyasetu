import os
import tempfile
import unittest

from app import create_app
from config import Config
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestLearningGoals(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "goals.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-goal-a", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-goal-b", role="student")

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_create_update_milestones_overdue_and_ownership(self):
        # Unrealistic goal (weekly < daily) rejected
        bad = self.client.post(
            "/api/insights/student/stu-goal-a/goals",
            json={
                "title": "Bad Goal",
                "daily_lesson_target": 5,
                "weekly_lesson_target": 2,
            },
            headers=self.stu_a["headers"],
        )
        self.assertEqual(bad.status_code, 400)

        # Past deadline rejected
        past = self.client.post(
            "/api/insights/student/stu-goal-a/goals",
            json={
                "title": "Past Goal",
                "deadline": "2020-01-01",
                "reference_date": "2026-02-10",
            },
            headers=self.stu_a["headers"],
        )
        self.assertEqual(past.status_code, 400)

        created = self.client.post(
            "/api/insights/student/stu-goal-a/goals",
            json={
                "title": "Complete Science Unit",
                "daily_lesson_target": 1,
                "weekly_lesson_target": 4,
                "deadline": "2026-02-20",
                "reference_date": "2026-02-10",
                "milestones": [
                    {"title": "Finish Ch 1", "target_value": 2},
                    {"title": "Finish Ch 2", "target_value": 2},
                ],
            },
            headers=self.stu_a["headers"],
        )
        self.assertEqual(created.status_code, 201, created.get_json())
        goal = created.get_json()["goal"]
        goal_id = goal["id"]
        m1_id = goal["milestones"][0]["id"]

        # Cross-student access blocked
        self.assertEqual(
            self.client.get(
                f"/api/insights/goals/{goal_id}/progress",
                headers=self.stu_b["headers"],
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.put(
                f"/api/insights/goals/{goal_id}",
                json={"status": "paused"},
                headers=self.stu_b["headers"],
            ).status_code,
            403,
        )

        # Update milestone 1 to completed
        upd = self.client.put(
            f"/api/insights/goals/{goal_id}",
            json={"milestone_updates": [{"milestone_id": m1_id, "current_value": 2}]},
            headers=self.stu_a["headers"],
        )
        self.assertEqual(upd.status_code, 200)

        prog = self.client.get(
            f"/api/insights/goals/{goal_id}/progress?reference_date=2026-02-15",
            headers=self.stu_a["headers"],
        )
        self.assertEqual(prog.status_code, 200)
        self.assertEqual(prog.get_json()["progress_percent"], 50.0)
        self.assertGreaterEqual(len(prog.get_json()["history"]), 2)

        # Overdue detection when reference_date > deadline
        overdue_list = self.client.get(
            "/api/insights/student/stu-goal-a/goals?status=overdue&reference_date=2026-02-25",
            headers=self.stu_a["headers"],
        )
        self.assertEqual(overdue_list.status_code, 200)
        self.assertEqual(len(overdue_list.get_json()["goals"]), 1)


if __name__ == "__main__":
    unittest.main()
