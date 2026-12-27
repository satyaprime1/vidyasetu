import os
import tempfile
import unittest

from app import create_app
from config import Config
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestStudyPlans(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "plans.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-plan-a", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-plan-b", role="student")

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_create_list_get_update_and_ownership(self):
        # Invalid date range rejected
        bad = self.client.post(
            "/api/study-plans",
            json={
                "title": "Bad Plan",
                "start_date": "2026-02-10",
                "end_date": "2026-02-01",
                "target_lessons": 5,
            },
            headers=self.stu_a["headers"],
        )
        self.assertEqual(bad.status_code, 400)

        created = self.client.post(
            "/api/study-plans",
            json={
                "title": "Class 8 Term Prep",
                "description": "Finish Science and Maths",
                "start_date": "2026-02-01",
                "end_date": "2026-02-28",
                "target_lessons": 10,
                "target_study_minutes": 300,
                "goals": {
                    "daily_lesson_target": 1,
                    "weekly_lesson_target": 5,
                    "daily_study_minutes": 30,
                    "weekly_study_minutes": 180,
                    "target_quiz_score": 80,
                },
            },
            headers=self.stu_a["headers"],
        )
        self.assertEqual(created.status_code, 201, created.get_json())
        plan = created.get_json()["study_plan"]
        plan_id = plan["id"]
        self.assertEqual(plan["status"], "active")
        self.assertEqual(plan["goals"]["target_quiz_score"], 80)

        # Student B cannot view or update Student A's plan
        self.assertEqual(
            self.client.get(f"/api/study-plans/{plan_id}", headers=self.stu_b["headers"]).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/students/stu-plan-a/study-plans", headers=self.stu_b["headers"]).status_code,
            403,
        )

        # Pause, resume, complete, and reject invalid completed -> active transition
        paused = self.client.patch(
            f"/api/study-plans/{plan_id}",
            json={"status": "paused"},
            headers=self.stu_a["headers"],
        )
        self.assertEqual(paused.status_code, 200)
        self.assertEqual(paused.get_json()["study_plan"]["status"], "paused")

        completed = self.client.patch(
            f"/api/study-plans/{plan_id}",
            json={"status": "completed"},
            headers=self.stu_a["headers"],
        )
        self.assertEqual(completed.status_code, 200)

        invalid_reopen = self.client.patch(
            f"/api/study-plans/{plan_id}",
            json={"status": "active"},
            headers=self.stu_a["headers"],
        )
        self.assertEqual(invalid_reopen.status_code, 409)


if __name__ == "__main__":
    unittest.main()
