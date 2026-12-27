import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestFrontendConsumerContracts(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "fe_contracts.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "svc-fe-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-fe-1", role="student")
        self.other = provision_and_login(self.app, student_id="stu-fe-2", role="student")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en, content_te)
                VALUES (1, 'SCI-8-01', 'Science', 'Class 8', 'Force', 'English content', 'Telugu content')
                """
            )

        q_res = self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 1,
                "title": "Force Quiz",
                "questions": [
                    {
                        "question_text": "SI unit of force?",
                        "options": ["Newton", "Joule"],
                        "correct_option": "Newton",
                    }
                ],
            },
            headers={"X-Internal-Service-Key": "svc-fe-key"},
        )
        self.quiz = q_res.get_json()["quiz"]
        self.q_id = str(self.quiz["questions"][0]["id"])

    def tearDown(self):
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_frontend_lesson_progress_quiz_recommendations_sync_and_portability_contracts(self):
        # 1. Lessons pagination contract
        l_res = self.client.get("/api/lessons?page=1&limit=10")
        self.assertEqual(l_res.status_code, 200)
        l_body = l_res.get_json()
        for key in ("lessons", "current_page", "page_size", "total_lessons", "total_pages", "has_next", "has_previous"):
            self.assertIn(key, l_body)

        # 2. Standardized error contract
        err_res = self.client.get("/api/lessons/invalid")
        self.assertEqual(err_res.status_code, 400)
        err_body = err_res.get_json()
        self.assertEqual(err_body["status"], "error")
        self.assertIn("error_code", err_body)
        self.assertIn("request_id", err_body)

        # 3. Progress submission & retrieval + ownership
        p_res = self.client.post(
            "/api/progress",
            json={"lesson_id": 1, "status": "in_progress", "completion_percent": 50},
            headers=self.stu["headers"],
        )
        self.assertEqual(p_res.status_code, 200)
        self.assertEqual(
            self.client.get("/api/progress/stu-fe-1", headers=self.other["headers"]).status_code,
            403,
        )

        # 4. Quiz submission & results
        q_sub = self.client.post(
            "/api/quiz/submit",
            json={
                "lesson_id": 1,
                "quiz_id": self.quiz.get("quiz_id", self.quiz.get("id")),
                "answers": {self.q_id: "Newton"},
            },
            headers=self.stu["headers"],
        )
        self.assertEqual(q_sub.status_code, 201)
        self.assertEqual(q_sub.get_json()["attempt"]["score"], 1)

        # 5. Recommendations & Sync retry idempotency
        rec = self.client.get("/api/recommendations", headers=self.stu["headers"])
        self.assertEqual(rec.status_code, 200)
        self.assertIn("recommendations", rec.get_json())

        evt = {
            "event_id": "fe-sync-1",
            "entity_type": "activity",
            "entity_id": "1",
            "event_type": "lesson_viewed",
            "client_timestamp": "2026-01-01T00:00:00Z",
            "payload": {"lesson_id": 1},
        }
        s1 = self.client.post("/api/sync", json={"events": [evt]}, headers=self.stu["headers"])
        s2 = self.client.post("/api/sync", json={"events": [evt]}, headers=self.stu["headers"])
        self.assertEqual(s1.status_code, 200)
        self.assertEqual(s2.status_code, 200)
        self.assertEqual(s2.get_json()["skipped_duplicate_ids"], ["fe-sync-1"])

        # 6. Portability export
        exp = self.client.get("/api/students/me/export", headers=self.stu["headers"])
        self.assertEqual(exp.status_code, 200)
        self.assertEqual(exp.get_json()["package"]["student_id"], "stu-fe-1")


if __name__ == "__main__":
    unittest.main()
