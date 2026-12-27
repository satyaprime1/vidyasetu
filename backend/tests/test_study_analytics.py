import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestStudyAnalytics(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "analytics.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-ana-1", role="student")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'SCI-8-01', 'Science', 'Class 8', 'Light', 'Optics')
                """
            )
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (2, 'MATH-8-01', 'Mathematics', 'Class 8', 'Algebra', 'Equations')
                """
            )

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_empty_student_activity_goals_and_overview(self):
        goals = self.client.get(
            "/api/students/stu-ana-1/study-goals?reference_date=2026-02-10",
            headers=self.stu["headers"],
        )
        self.assertEqual(goals.status_code, 200)
        self.assertFalse(goals.get_json()["has_active_goals"])
        self.assertEqual(goals.get_json()["daily"]["status"], "no_goals")

        overview = self.client.get(
            "/api/students/stu-ana-1/study-planner/overview?reference_date=2026-02-10",
            headers=self.stu["headers"],
        )
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.get_json()["analytics"]["current_study_streak_days"], 0)

    def test_goals_streaks_upcoming_missed_and_adaptive_adjustments(self):
        plan_res = self.client.post(
            "/api/study-plans",
            json={
                "title": "Term 2",
                "start_date": "2026-02-01",
                "end_date": "2026-02-28",
                "target_lessons": 4,
                "goals": {
                    "daily_lesson_target": 1,
                    "weekly_lesson_target": 3,
                    "daily_study_minutes": 20,
                    "weekly_study_minutes": 60,
                },
            },
            headers=self.stu["headers"],
        )
        plan_id = plan_res.get_json()["study_plan"]["id"]

        # Schedule one overdue session (2026-02-08) and one today session (2026-02-10)
        self.client.post(
            f"/api/study-plans/{plan_id}/sessions",
            json={
                "lesson_id": 2,
                "subject_or_topic": "Mathematics",
                "scheduled_date": "2026-02-08",
                "start_time": "09:00",
                "planned_duration_minutes": 30,
            },
            headers=self.stu["headers"],
        )
        today_s = self.client.post(
            f"/api/study-plans/{plan_id}/sessions",
            json={
                "lesson_id": 1,
                "subject_or_topic": "Science",
                "scheduled_date": "2026-02-10",
                "start_time": "14:00",
                "planned_duration_minutes": 30,
            },
            headers=self.stu["headers"],
        ).get_json()["session"]

        # Record 2 consecutive verified lesson completion days (2026-02-09 and 2026-02-10)
        self.client.post(
            "/api/progress",
            json={
                "lesson_id": 1,
                "status": "completed",
                "activity_timestamp": "2026-02-10T10:00:00Z",
            },
            headers=self.stu["headers"],
        )
        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id)
                VALUES ('stu-ana-1', 2, 'completed', 100, '2026-02-09T10:00:00Z', 'evt-streak-1')
                """
            )
            # Mark today's session completed on 2026-02-10 with verified 25 mins
            conn.execute(
                """
                UPDATE study_sessions
                SET status = 'completed', completed_at = '2026-02-10T14:25:00+00:00', actual_study_minutes = 25
                WHERE id = ?
                """,
                (today_s["id"],),
            )

        upcoming = self.client.get(
            "/api/students/stu-ana-1/study-planner/upcoming?reference_date=2026-02-10",
            headers=self.stu["headers"],
        )
        self.assertEqual(upcoming.status_code, 200)
        self.assertEqual(len(upcoming.get_json()["overdue_sessions"]), 1)

        overview = self.client.get(
            "/api/students/stu-ana-1/study-planner/overview?reference_date=2026-02-10",
            headers=self.stu["headers"],
        ).get_json()
        ana = overview["analytics"]
        self.assertEqual(ana["daily_goal"]["status"], "achieved")
        self.assertEqual(ana["current_study_streak_days"], 2)
        self.assertEqual(ana["longest_study_streak_days"], 2)
        self.assertEqual(ana["missed_sessions"], 1)
        self.assertEqual(ana["completed_scheduled_sessions"], 1)
        self.assertEqual(len(ana["subject_wise_summary"]), 2)


if __name__ == "__main__":
    unittest.main()
