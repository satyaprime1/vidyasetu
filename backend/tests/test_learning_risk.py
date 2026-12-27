import os
import tempfile
import unittest

from database import db_transaction, init_db
from services.learning_risk_service import evaluate_student_learning_risk


class TestLearningRiskEngine(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "risk.db")
        init_db(self.db_path)

        with db_transaction(self.db_path) as conn:
            for lid in (1, 2, 3):
                conn.execute(
                    "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                    "VALUES (?, ?, 'Science', 'Class 8', ?, 'Body')",
                    (lid, f"SCI-{lid}", f"Lesson {lid}"),
                )
            conn.execute("INSERT INTO quizzes (id, lesson_id, title) VALUES (1, 1, 'Q')")
            for qid in range(1, 5):
                conn.execute(
                    "INSERT INTO quiz_questions (id, quiz_id, question_text, options_json, correct_option) "
                    "VALUES (?, 1, ?, '[\"A\",\"B\"]', 'A')",
                    (qid, f"Q{qid}"),
                )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_missing_data_is_low_risk_and_insufficient(self):
        res = evaluate_student_learning_risk(
            self.db_path, "stu-none", reference_date="2026-02-20"
        )
        self.assertEqual(res["risk_level"], "Low")
        self.assertTrue(res["insufficient_data"])
        self.assertEqual(res["indicators"], [])

    def test_high_risk_triggered_by_inactivity_declining_quiz_and_low_completion(self):
        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, revision_count, last_accessed_at, sync_event_id) "
                "VALUES ('stu-risk', 1, 'in_progress', 20, 3, '2026-01-10T10:00:00Z', 'lp-1')"
            )
            conn.execute(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, revision_count, last_accessed_at, sync_event_id) "
                "VALUES ('stu-risk', 2, 'in_progress', 10, 1, '2026-01-10T10:00:00Z', 'lp-2')"
            )
            conn.execute(
                "INSERT INTO quiz_attempts (id, student_id, lesson_id, quiz_id, score, total_questions, attempted_at, sync_event_id) "
                "VALUES (1, 'stu-risk', 1, 1, 9, 10, '2026-01-05T10:00:00Z', 'qa-1')"
            )
            conn.execute(
                "INSERT INTO quiz_attempts (id, student_id, lesson_id, quiz_id, score, total_questions, attempted_at, sync_event_id) "
                "VALUES (2, 'stu-risk', 1, 1, 8, 10, '2026-01-06T10:00:00Z', 'qa-2')"
            )
            conn.execute(
                "INSERT INTO quiz_attempts (id, student_id, lesson_id, quiz_id, score, total_questions, attempted_at, sync_event_id) "
                "VALUES (3, 'stu-risk', 1, 1, 3, 10, '2026-01-10T10:00:00Z', 'qa-3')"
            )
            for qid in (1, 2, 3):
                conn.execute(
                    "INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct) "
                    "VALUES (3, ?, 'B', 0)",
                    (qid,),
                )

        res = evaluate_student_learning_risk(
            self.db_path, "stu-risk", reference_date="2026-02-20"
        )
        self.assertEqual(res["risk_level"], "High")
        self.assertTrue(res["needs_support"])
        codes = {i["code"] for i in res["indicators"]}
        self.assertIn("prolonged_inactivity", codes)
        self.assertIn("declining_quiz_performance", codes)
        self.assertIn("repeated_incorrect_answers", codes)
        self.assertIn("low_lesson_completion", codes)


if __name__ == "__main__":
    unittest.main()
