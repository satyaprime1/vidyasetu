import os
import tempfile
import threading
import unittest

from app import create_app
from config import Config
from database import db_session, db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestStudySessions(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "sessions.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-sess-1", role="student")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'MATH-8-01', 'Mathematics', 'Class 8', 'Algebra', 'Content')
                """
            )

        plan_res = self.client.post(
            "/api/study-plans",
            json={
                "title": "Maths Plan",
                "start_date": "2026-02-01",
                "end_date": "2026-02-28",
                "target_lessons": 4,
            },
            headers=self.stu["headers"],
        )
        self.plan_id = plan_res.get_json()["study_plan"]["id"]

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_schedule_overlap_reschedule_and_lifecycle_without_auto_lesson_complete(self):
        # Invalid lesson reference -> 404
        bad_lesson = self.client.post(
            f"/api/study-plans/{self.plan_id}/sessions",
            json={
                "lesson_id": 999,
                "subject_or_topic": "Missing",
                "scheduled_date": "2026-02-10",
                "start_time": "09:00",
                "planned_duration_minutes": 30,
            },
            headers=self.stu["headers"],
        )
        self.assertEqual(bad_lesson.status_code, 404)

        # Valid session
        s1_res = self.client.post(
            f"/api/study-plans/{self.plan_id}/sessions",
            json={
                "lesson_id": 1,
                "subject_or_topic": "Algebra",
                "scheduled_date": "2026-02-10",
                "start_time": "09:00",
                "planned_duration_minutes": 60,
            },
            headers=self.stu["headers"],
        )
        self.assertEqual(s1_res.status_code, 201)
        s1_id = s1_res.get_json()["session"]["id"]

        # Overlapping session -> 409
        overlap = self.client.post(
            f"/api/study-plans/{self.plan_id}/sessions",
            json={
                "subject_or_topic": "Science",
                "scheduled_date": "2026-02-10",
                "start_time": "09:30",
                "planned_duration_minutes": 30,
            },
            headers=self.stu["headers"],
        )
        self.assertEqual(overlap.status_code, 409)

        # Reschedule s1
        resched = self.client.patch(
            f"/api/study-sessions/{s1_id}",
            json={"start_time": "10:00"},
            headers=self.stu["headers"],
        )
        self.assertEqual(resched.status_code, 200)
        self.assertEqual(resched.get_json()["session"]["start_time"], "10:00")

        # Start -> Pause -> Resume -> Complete -> Duplicate complete rejected
        self.assertEqual(
            self.client.post(f"/api/study-sessions/{s1_id}/start", headers=self.stu["headers"]).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(f"/api/study-sessions/{s1_id}/pause", headers=self.stu["headers"]).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(f"/api/study-sessions/{s1_id}/resume", headers=self.stu["headers"]).status_code,
            200,
        )
        comp = self.client.post(
            f"/api/study-sessions/{s1_id}/complete", headers=self.stu["headers"]
        )
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(comp.get_json()["session"]["status"], "completed")

        dup_comp = self.client.post(
            f"/api/study-sessions/{s1_id}/complete", headers=self.stu["headers"]
        )
        self.assertEqual(dup_comp.status_code, 409)

        # Lesson 1 must NOT be automatically marked completed in learning_progress
        with db_session(self.db_path) as conn:
            lp = conn.execute(
                "SELECT status FROM learning_progress WHERE student_id = 'stu-sess-1' AND lesson_id = 1"
            ).fetchone()
            self.assertIsNone(lp)

    def test_concurrent_session_completion_only_succeeds_once(self):
        s_res = self.client.post(
            f"/api/study-plans/{self.plan_id}/sessions",
            json={
                "subject_or_topic": "Concurrent",
                "scheduled_date": "2026-02-11",
                "start_time": "11:00",
                "planned_duration_minutes": 30,
            },
            headers=self.stu["headers"],
        )
        sid = s_res.get_json()["session"]["id"]
        self.client.post(f"/api/study-sessions/{sid}/start", headers=self.stu["headers"])

        codes = []
        lock = threading.Lock()

        def _complete():
            c = self.app.test_client()
            res = c.post(
                f"/api/study-sessions/{sid}/complete", headers=self.stu["headers"]
            )
            with lock:
                codes.append(res.status_code)

        t1 = threading.Thread(target=_complete)
        t2 = threading.Thread(target=_complete)
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        self.assertEqual(sorted(codes), [200, 409])


if __name__ == "__main__":
    unittest.main()
