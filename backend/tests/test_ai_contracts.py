import os
import tempfile
import time
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.ai_provider import (
    AssistantProvider,
    clear_assistant_provider,
    register_assistant_provider,
)
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class _GoodProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "mock_gemini"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        return {
            "answer": f"[{language}] {question}",
            "language": language,
            "source": self.provider_name,
        }


class _BadShapeProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "bad_shape"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        return {"unexpected": True}


class _TimeoutProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "timeout_provider"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        time.sleep(0.25)
        return {"answer": "late", "language": language, "source": self.provider_name}


class TestAIContracts(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        clear_assistant_provider()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "ai_contracts.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            AI_PROVIDER_TIMEOUT_SECONDS = 0.05
            INTERNAL_SERVICE_API_KEY = "svc-ai-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-ai", role="student")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'SCI-8-01', 'Science', 'Class 8', 'Light', 'Optics')
                """
            )

    def tearDown(self):
        clear_assistant_provider()
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_assistant_provider_success_unavailable_malformed_and_timeout(self):
        unavail = self.client.post(
            "/api/assistant",
            json={"question": "What is reflection?", "language": "en", "lesson_id": 1},
            headers=self.stu["headers"],
        )
        self.assertEqual(unavail.status_code, 503)
        self.assertEqual(unavail.get_json()["error"]["code"], "AI_PROVIDER_UNAVAILABLE")

        register_assistant_provider(_GoodProvider())
        ok = self.client.post(
            "/api/assistant",
            json={"question": "What is reflection?", "language": "bilingual", "lesson_id": 1, "subject_context": "Science"},
            headers=self.stu["headers"],
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.get_json()["source"], "mock_gemini")

        register_assistant_provider(_BadShapeProvider())
        bad = self.client.post(
            "/api/assistant",
            json={"question": "What is reflection?", "language": "en"},
            headers=self.stu["headers"],
        )
        self.assertEqual(bad.status_code, 502)

        register_assistant_provider(_TimeoutProvider())
        to = self.client.post(
            "/api/assistant",
            json={"question": "What is reflection?", "language": "en"},
            headers=self.stu["headers"],
        )
        self.assertEqual(to.status_code, 504)

    def test_ai_generated_quiz_contract_and_server_grading(self):
        gen = self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 1,
                "title": "AI Optics Quiz",
                "subject": "Science",
                "difficulty": "medium",
                "questions": [
                    {
                        "question_text": "Light travels in?",
                        "question_type": "mcq",
                        "options": ["Straight lines", "Zigzag"],
                        "correct_option": "Straight lines",
                        "explanation": "Rectilinear propagation of light.",
                    }
                ],
            },
            headers={"X-Internal-Service-Key": "svc-ai-key"},
        )
        self.assertEqual(gen.status_code, 201)
        quiz = gen.get_json()["quiz"]
        qid = str(quiz["questions"][0]["id"])
        self.assertNotIn("correct_option", quiz["questions"][0])

        sub = self.client.post(
            "/api/quiz/submit",
            json={
                "lesson_id": 1,
                "quiz_id": quiz.get("quiz_id", quiz.get("id")),
                "answers": {qid: "Straight lines"},
            },
            headers=self.stu["headers"],
        )
        self.assertEqual(sub.status_code, 201)
        self.assertEqual(sub.get_json()["attempt"]["score"], 1)


if __name__ == "__main__":
    unittest.main()
