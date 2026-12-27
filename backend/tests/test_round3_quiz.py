"""Round 3 tests for AI-Generated Quiz Management, Evaluation, and History."""

import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestRound3QuizManagement(unittest.TestCase):
    """Verify /api/quiz/generate, /api/quiz/submit (with explanations), and /api/quiz/attempts."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r3_quiz.db")
        self.app = create_app(
            config_overrides={"TESTING": True, "DATABASE_PATH": self.db_path}
        )
        self.client = make_authenticated_client(self.app)
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
                )
        finally:
            conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_generate_persist_submit_explanations_and_history(self):
        gen_res = self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 1,
                "title": "AI Force Quiz",
                "subject": "Science",
                "difficulty": "medium",
                "questions": [
                    {
                        "question_text": "What is the SI unit of force?",
                        "question_type": "mcq",
                        "options": ["Newton", "Joule", "Watt"],
                        "correct_answer": "Newton",
                        "explanation": "Force is measured in Newtons (N).",
                    },
                    {
                        "question_text": "Gravity is a non-contact force.",
                        "question_type": "true_false",
                        "options": ["True", "False"],
                        "correct_answer": "True",
                        "explanation": "Gravity acts at a distance without physical contact.",
                    },
                ],
            },
        )
        self.assertEqual(gen_res.status_code, 201)
        quiz = gen_res.get_json()["quiz"]
        self.assertEqual(quiz["question_count"], 2)
        self.assertNotIn("correct_answer", quiz["questions"][0])
        self.assertNotIn("correct_option", quiz["questions"][0])

        # Submit answers (1 correct, 1 wrong) + untrusted client score=100
        q1_id = quiz["questions"][0]["id"]
        q2_id = quiz["questions"][1]["id"]
        sub_res = self.client.post(
            "/api/quiz/submit",
            json={
                "student_id": "stu_q1",
                "quiz_id": quiz["quiz_id"],
                "score": 100,
                "answers": {str(q1_id): "Newton", str(q2_id): "False"},
            },
        )
        self.assertEqual(sub_res.status_code, 201)
        attempt = sub_res.get_json()["attempt"]
        self.assertEqual(attempt["score"], 1)
        self.assertEqual(attempt["correct_count"], 1)
        self.assertEqual(attempt["incorrect_count"], 1)
        self.assertEqual(attempt["percentage"], 50.0)
        self.assertIn("explanation", attempt["results"][0])
        self.assertEqual(
            attempt["results"][0]["explanation"], "Force is measured in Newtons (N)."
        )

        # Verify quiz_responses persisted in SQLite
        conn = get_db_connection(self.db_path)
        try:
            resp_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM quiz_responses WHERE attempt_id = ?;",
                (attempt["attempt_id"],),
            ).fetchone()["c"]
            self.assertEqual(resp_cnt, 2)
        finally:
            conn.close()

        # Verify attempt history endpoint
        hist_res = self.client.get("/api/quiz/attempts?student_id=stu_q1")
        self.assertEqual(hist_res.status_code, 200)
        hb = hist_res.get_json()
        self.assertEqual(len(hb["attempts"]), 1)
        self.assertEqual(hb["attempts"][0]["correct_count"], 1)
        self.assertEqual(hb["attempts"][0]["incorrect_count"], 1)
        self.assertEqual(hb["topic_results"][0]["subject"], "Science")

    def test_invalid_generated_quiz_and_db_failure(self):
        bad_opt = self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 1,
                "questions": [
                    {
                        "question_text": "Q?",
                        "options": ["A", "B"],
                        "correct_answer": "Z",
                    }
                ],
            },
        )
        self.assertEqual(bad_opt.status_code, 400)

        missing_lesson = self.client.post(
            "/api/quiz/generate",
            json={
                "lesson_id": 999,
                "questions": [
                    {
                        "question_text": "Q?",
                        "options": ["A", "B"],
                        "correct_answer": "A",
                    }
                ],
            },
        )
        self.assertEqual(missing_lesson.status_code, 404)

        os.remove(self.db_path)
        db_err = self.client.get("/api/quiz/attempts?student_id=stu_q1")
        self.assertEqual(db_err.status_code, 500)


if __name__ == "__main__":
    unittest.main()
