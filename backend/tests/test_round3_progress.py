"""Round 3 tests for extended Student Learning Progress APIs."""

import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestRound3Progress(unittest.TestCase):
    """Verify GET /api/progress, revision tracking, topic performance, and activity."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r3_progress.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = make_authenticated_client(self.app)
        self._seed_lessons()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_lessons(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
                )
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('MATH-1', 'Mathematics', 'Class 8', 'Algebra', 'Algebra content');"
                )
        finally:
            conn.close()

    def test_completed_pending_revision_and_topic_performance(self):
        # Complete Science lesson with revision flag
        r1 = self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_r3",
                "lesson_id": 1,
                "status": "completed",
                "completion_percent": 100,
                "is_revision": True,
                "activity_timestamp": "2026-12-27T01:00:00Z",
            },
        )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.get_json()["progress"]["revision_count"], 1)

        # Revise again -> revision_count increments to 2
        r2 = self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_r3",
                "lesson_id": 1,
                "status": "completed",
                "is_revision": True,
                "activity_timestamp": "2026-12-27T02:00:00Z",
            },
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json()["progress"]["revision_count"], 2)

        # Retrieve progress via path and query endpoints
        p_res = self.client.get("/api/progress/stu_r3")
        self.assertEqual(p_res.status_code, 200)
        pb = p_res.get_json()
        self.assertEqual(len(pb["completed_lessons"]), 1)
        self.assertEqual(pb["completed_lessons"][0]["lesson_id"], 1)
        self.assertEqual(len(pb["pending_lessons"]), 1)
        self.assertEqual(pb["pending_lessons"][0]["lesson_id"], 2)
        self.assertEqual(len(pb["revision_activity"]), 1)
        self.assertEqual(pb["revision_activity"][0]["revision_count"], 2)
        self.assertEqual(len(pb["recent_activity"]), 2)
        self.assertEqual(len(pb["topic_performance"]), 2)

        q_res = self.client.get("/api/progress?student_id=stu_r3")
        self.assertEqual(q_res.status_code, 200)
        self.assertEqual(q_res.get_json()["student_id"], "stu_r3")

    def test_invalid_student_id_and_lesson_id(self):
        res_empty = self.client.get("/api/progress?student_id=")
        self.assertEqual(res_empty.status_code, 400)

        res_path_blank = self.client.get("/api/progress/%20%20")
        self.assertEqual(res_path_blank.status_code, 400)

        bad_lesson = self.client.post(
            "/api/progress",
            json={"student_id": "stu_r3", "lesson_id": -5, "status": "completed"},
        )
        self.assertEqual(bad_lesson.status_code, 400)

        missing_lesson = self.client.post(
            "/api/progress",
            json={"student_id": "stu_r3", "lesson_id": 999, "status": "completed"},
        )
        self.assertEqual(missing_lesson.status_code, 404)


if __name__ == "__main__":
    unittest.main()
