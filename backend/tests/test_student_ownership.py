import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.ai_provider import AssistantProvider, clear_assistant_provider, register_assistant_provider
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class _StubAssistant(AssistantProvider):
    @property
    def provider_name(self):
        return "stub"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        return {"answer": "Stubbed answer", "language": language, "source": "stub"}


class TestStudentOwnership(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        register_assistant_provider(_StubAssistant())
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "ownership.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "svc-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu_a = provision_and_login(self.app, student_id="stu-a", role="student")
        self.stu_b = provision_and_login(self.app, student_id="stu-b", role="student")
        self.admin = provision_and_login(self.app, student_id="adm-1", role="admin")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'MATH-8-01', 'Mathematics', 'Class 8', 'Fractions', 'Content')
                """
            )

        q_res = self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 1,
                "title": "Fractions Quiz",
                "questions": [
                    {
                        "question_text": "1/2 + 1/2 = ?",
                        "options": ["1", "2"],
                        "correct_option": "1",
                    }
                ],
            },
            headers={"X-Internal-Service-Key": "svc-key"},
        )
        self.quiz = q_res.get_json()["quiz"]
        self.q_id = str(self.quiz["questions"][0]["id"])

    def tearDown(self):
        clear_assistant_provider()
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_student_own_access_and_cross_student_blocked(self):
        # Student A records own progress & quiz & sync & assistant
        p_ok = self.client.post(
            "/api/progress",
            json={"student_id": "stu-a", "lesson_id": 1, "status": "in_progress"},
            headers=self.stu_a["headers"],
        )
        self.assertEqual(p_ok.status_code, 200)
        self.assertEqual(
            self.client.get("/api/progress/stu-a", headers=self.stu_a["headers"]).status_code,
            200,
        )

        # Student B cannot read or write Student A's progress
        self.assertEqual(
            self.client.get("/api/progress/stu-a", headers=self.stu_b["headers"]).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/progress",
                json={"student_id": "stu-a", "lesson_id": 1, "status": "completed"},
                headers=self.stu_b["headers"],
            ).status_code,
            403,
        )

        # Quiz ownership
        self.assertEqual(
            self.client.post(
                "/api/quiz/submit",
                json={
                    "student_id": "stu-a",
                    "lesson_id": 1,
                    "quiz_id": self.quiz.get("quiz_id", self.quiz.get("id")),
                    "answers": {self.q_id: "1"},
                },
                headers=self.stu_b["headers"],
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/quiz/attempts?student_id=stu-a", headers=self.stu_b["headers"]
            ).status_code,
            403,
        )

        # Recommendations & Insights ownership
        self.assertEqual(
            self.client.get(
                "/api/recommendations?student_id=stu-a", headers=self.stu_b["headers"]
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/insights?student_id=stu-a", headers=self.stu_b["headers"]
            ).status_code,
            403,
        )

        # Sync ownership (top-level and per-event batch check)
        self.assertEqual(
            self.client.post(
                "/api/sync",
                json={
                    "student_id": "stu-b",
                    "events": [
                        {
                            "event_id": "evt-cross-1",
                            "student_id": "stu-a",
                            "entity_type": "activity",
                            "entity_id": "1",
                            "event_type": "lesson_viewed",
                            "client_timestamp": "2026-01-01T00:00:00Z",
                            "payload": {"lesson_id": 1},
                        }
                    ],
                },
                headers=self.stu_b["headers"],
            ).status_code,
            403,
        )

        # Assistant ownership
        self.assertEqual(
            self.client.post(
                "/api/assistant",
                json={"student_id": "stu-a", "question": "Explain", "language": "en"},
                headers=self.stu_b["headers"],
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/assistant",
                json={"question": "Explain", "language": "en"},
                headers=self.stu_a["headers"],
            ).status_code,
            200,
        )


if __name__ == "__main__":
    unittest.main()
