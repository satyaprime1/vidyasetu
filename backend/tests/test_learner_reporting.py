"""Unit tests for Round 7 Evidence-Backed Learner Reporting Service."""

import os
import tempfile
import unittest

from database import get_db_connection, init_db
from services.learner_reporting_service import (
    build_assessment_history_report,
    build_learner_activity_report,
    build_topic_progress_report,
    export_learner_activity_report_csv,
)


class TestLearnerReportingService(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "reporting.db")
        init_db(self.db_path)
        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES (1, 'SCI-01', 'Science', 'Class 8', '=FORMULA_TITLE', 'Content')
                """
            )
            conn.execute(
                """
                INSERT INTO quizzes (id, lesson_id, title)
                VALUES (10, 1, 'Science Quiz')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_questions (id, quiz_id, question_text, options_json, correct_option)
                VALUES (100, 10, 'Q1?', '["A","B"]', 'A')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_attempts (
                    id, student_id, lesson_id, score, total_questions, answers_json, attempted_at, sync_event_id
                )
                VALUES (20, 'stu-1', 1, 1, 1, '{"100":"A"}', '2026-12-20T10:00:00Z', 'rep-quiz-1')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct)
                VALUES (20, 100, 'A', 1)
                """
            )
            conn.execute(
                """
                INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id, updated_at)
                VALUES ('stu-1', 1, '+NoteFormula', 'Body', 'en', 'rep-note-1', '2026-12-21T10:00:00Z')
                """
            )
            conn.commit()
        finally:
            conn.close()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_reports_and_formula_safe_csv(self):
        act_report = build_learner_activity_report(self.db_path, "stu-1", page=1, limit=20)
        self.assertEqual(act_report["report_type"], "learner_activity_report")
        self.assertEqual(act_report["pagination"]["total_records"], 2)

        csv_text = export_learner_activity_report_csv(act_report)
        self.assertIn("'=FORMULA_TITLE", csv_text)

        assess_report = build_assessment_history_report(self.db_path, "stu-1")
        self.assertEqual(assess_report["report_type"], "assessment_history_report")
        self.assertEqual(len(assess_report["assessments"]), 1)
        self.assertNotIn("correct_option", str(assess_report))
        self.assertNotIn("answers_json", str(assess_report))

        topic_report = build_topic_progress_report(self.db_path, "stu-1")
        self.assertEqual(topic_report["report_type"], "topic_progress_report")
        self.assertGreaterEqual(topic_report["topic_count"], 1)


if __name__ == "__main__":
    unittest.main()
