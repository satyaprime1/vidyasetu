"""Tests for Learning Insights and AI Assistant Interface APIs."""

import json
import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection
from services.ai_provider import (
    AssistantProvider,
    clear_assistant_provider,
    register_assistant_provider,
)
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class _DummyProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "mock_provider"

    def generate_answer(self, question, language, lesson_context=None):
        return {
            "answer": f"Mock answer ({language}) for: {question}",
            "language": language,
            "source": self.provider_name,
        }


class TestInsightsAndAssistant(unittest.TestCase):
    """Verify /api/insights and /api/assistant."""

    def setUp(self):
        clear_assistant_provider()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_insights_ai.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = make_authenticated_client(self.app)
        self._seed_data()

    def tearDown(self):
        clear_assistant_provider()
        self.temp_dir.cleanup()

    def _seed_data(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-8-01', 'Science', 'Class 8', 'Force and Pressure', 'Content');"
                )
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('MATH-8-01', 'Mathematics', 'Class 8', 'Linear Equations', 'Content');"
                )
                conn.execute(
                    "INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Force Quiz');"
                )
                conn.execute(
                    "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                    "VALUES (1, 'Q1?', ?, 'A');",
                    (json.dumps(["A", "B"]),),
                )
                conn.execute(
                    "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                    "VALUES (1, 'Q2?', ?, 'B');",
                    (json.dumps(["A", "B"]),),
                )
        finally:
            conn.close()

    def test_insights_with_no_activity_avoids_division_by_zero(self):
        res = self.client.get("/api/insights?student_id=new_student")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["completed_lessons"], 0)
        self.assertEqual(body["total_lessons"], 2)
        self.assertEqual(body["quiz_attempts"], 0)
        self.assertEqual(body["average_quiz_score"], 0.0)
        self.assertEqual(body["topics_requiring_revision"], [])

    def test_insights_missing_student_id_returns_400(self):
        res = self.client.get("/api/insights")
        self.assertEqual(res.status_code, 400)

    def test_insights_real_calculations_and_revision_topics(self):
        # Submit quiz with 0/2 (0%) -> below default 60% threshold
        self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_1", "quiz_id": 1, "answers": {"1": "B", "2": "A"}},
        )
        self.client.post(
            "/api/progress",
            json={"student_id": "stu_1", "lesson_id": 2, "status": "completed"},
        )

        res = self.client.get("/api/insights?student_id=stu_1")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["completed_lessons"], 1)
        self.assertEqual(body["total_lessons"], 2)
        self.assertEqual(body["quiz_attempts"], 1)
        self.assertEqual(body["average_quiz_score"], 0.0)
        self.assertEqual(len(body["topics_requiring_revision"]), 1)
        self.assertEqual(
            body["topics_requiring_revision"][0]["title"], "Force and Pressure"
        )

    def test_assistant_validation_and_unavailable_provider(self):
        bad_req = self.client.post("/api/assistant", json={"question": ""})
        self.assertEqual(bad_req.status_code, 400)

        bad_lang = self.client.post(
            "/api/assistant", json={"question": "What is force?", "language": "fr"}
        )
        self.assertEqual(bad_lang.status_code, 400)

        missing_lesson = self.client.post(
            "/api/assistant",
            json={"question": "Explain force", "language": "en", "lesson_id": 999},
        )
        self.assertEqual(missing_lesson.status_code, 404)

        unavail = self.client.post(
            "/api/assistant",
            json={"question": "Explain force", "language": "te", "lesson_id": 1},
        )
        self.assertEqual(unavail.status_code, 503)
        body = unavail.get_json()
        self.assertEqual(body["status"], "unavailable")
        self.assertIsNone(body["answer"])
        self.assertEqual(body["source"], "none")
        self.assertEqual(body["error"]["code"], "AI_PROVIDER_UNAVAILABLE")

    def test_assistant_delegates_when_provider_registered(self):
        register_assistant_provider(_DummyProvider())
        res = self.client.post(
            "/api/assistant",
            json={"question": "What is pressure?", "language": "bilingual"},
        )
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["source"], "mock_provider")
        self.assertIn("What is pressure?", body["answer"])

    def test_database_error_handling_returns_500(self):
        os.remove(self.db_path)
        res = self.client.get("/api/lessons")
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.get_json()["status"], "error")


if __name__ == "__main__":
    unittest.main()
