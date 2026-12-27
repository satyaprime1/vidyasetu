import os
import tempfile
import unittest

from database import db_transaction, init_db
from services.learning_insights_service import (
    get_student_learning_overview,
    get_student_quiz_and_progress_trends,
    get_student_topic_performance,
    invalidate_insights_cache,
)


class TestLearningInsightsService(unittest.TestCase):
    def setUp(self):
        invalidate_insights_cache()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "insights_svc.db")
        init_db(self.db_path)

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Force', 'Body')"
            )
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (2, 'MATH-1', 'Mathematics', 'Class 8', 'Algebra', 'Body')"
            )
            conn.execute(
                "INSERT INTO quizzes (id, lesson_id, title) VALUES (1, 1, 'Force Quiz')"
            )
            conn.execute(
                "INSERT INTO quizzes (id, lesson_id, title) VALUES (2, 2, 'Algebra Quiz')"
            )
            conn.execute(
                "INSERT INTO quiz_questions (id, quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 1, 'Q1', '[\"A\",\"B\"]', 'A')"
            )
            conn.execute(
                "INSERT INTO quiz_questions (id, quiz_id, question_text, options_json, correct_option) "
                "VALUES (2, 2, 'Q2', '[\"A\",\"B\"]', 'A')"
            )

    def tearDown(self):
        invalidate_insights_cache()
        self.tmpdir.cleanup()

    def test_empty_student_handled_cleanly(self):
        ov = get_student_learning_overview(self.db_path, "stu-empty", reference_date="2026-02-15")
        self.assertFalse(ov["has_activity"])
        self.assertEqual(ov["lesson_summary"]["completion_rate_percent"], 0.0)
        self.assertEqual(len(ov["incomplete_lessons"]), 2)

    def test_overview_trends_topics_and_cache_invalidation(self):
        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, revision_count, last_accessed_at, sync_event_id) "
                "VALUES ('stu-1', 1, 'completed', 100, 1, '2026-02-14T10:00:00Z', 's1')"
            )
            conn.execute(
                "INSERT INTO learning_progress (student_id, lesson_id, status, completion_percent, revision_count, last_accessed_at, sync_event_id) "
                "VALUES ('stu-1', 2, 'in_progress', 40, 2, '2026-02-14T11:00:00Z', 's2')"
            )
            conn.execute(
                "INSERT INTO quiz_attempts (id, student_id, lesson_id, quiz_id, score, total_questions, attempted_at, sync_event_id) "
                "VALUES (1, 'stu-1', 1, 1, 9, 10, '2026-02-10T10:00:00Z', 'q1')"
            )
            conn.execute(
                "INSERT INTO quiz_attempts (id, student_id, lesson_id, quiz_id, score, total_questions, attempted_at, sync_event_id) "
                "VALUES (2, 'stu-1', 2, 2, 4, 10, '2026-02-14T10:00:00Z', 'q2')"
            )
            for i in range(3):
                conn.execute(
                    "INSERT INTO quiz_questions (id, quiz_id, question_text, options_json, correct_option) "
                    "VALUES (?, 2, ?, '[\"A\",\"B\"]', 'A')",
                    (10 + i, f"Q{10+i}"),
                )
                conn.execute(
                    "INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct) "
                    "VALUES (2, ?, 'B', 0)",
                    (10 + i,),
                )
            conn.execute(
                "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, client_timestamp) "
                "VALUES ('e1', 'stu-1', 'lesson_viewed', 'lesson', '1', '2026-02-14T10:00:00Z')"
            )

        ov = get_student_learning_overview(self.db_path, "stu-1", reference_date="2026-02-15")
        self.assertTrue(ov["has_activity"])
        self.assertFalse(ov["stopped_progressing"])
        self.assertEqual(ov["summaries"]["weekly"]["events_count"], 1)
        self.assertEqual(ov["summaries"]["monthly"]["lessons_completed"], 1)
        self.assertEqual(ov["lesson_summary"]["completion_rate_percent"], 50.0)
        self.assertEqual(ov["lesson_summary"]["total_revisions"], 3)

        stalled = get_student_learning_overview(self.db_path, "stu-1", reference_date="2026-03-10")
        self.assertTrue(stalled["stopped_progressing"])

        trends = get_student_quiz_and_progress_trends(
            self.db_path, "stu-1", days=30, reference_date="2026-02-15"
        )
        self.assertEqual(trends["trend_direction"], "declining")
        self.assertEqual(len(trends["quiz_trends"]), 2)

        topics = get_student_topic_performance(self.db_path, "stu-1")
        self.assertIn("Science", topics["strengths"])
        self.assertIn("Mathematics", topics["weaknesses"])


if __name__ == "__main__":
    unittest.main()
