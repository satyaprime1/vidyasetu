"""Service-level tests for Round 7 Unified Learner Evidence Service."""

import os
import tempfile
import unittest

from database import get_db_connection, init_db
from services.learner_evidence_service import (
    LearnerEvidenceError,
    get_learner_evidence_by_topic,
    get_learner_evidence_history,
    get_learner_evidence_summary,
    list_supported_evidence_types,
    query_learner_evidence,
)


class TestLearnerEvidenceService(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "evidence_service.db")
        init_db(self.db_path)
        self._seed_data()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _seed_data(self):
        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES
                    (1, 'MATH-01', 'Mathematics', 'Class 8', 'Linear Equations', 'Content 1'),
                    (2, 'SCI-01', 'Science', 'Class 8', 'Force and Pressure', 'Content 2')
                """
            )
            conn.execute(
                """
                INSERT INTO learning_progress (
                    student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id
                )
                VALUES ('stu-1', 1, 'completed', 100, '2026-12-20T10:00:00Z', 'ev-prog-1')
                """
            )
            conn.execute(
                """
                INSERT INTO quizzes (id, lesson_id, title)
                VALUES (10, 1, 'Linear Equations Quiz')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_questions (id, quiz_id, question_text, options_json, correct_option)
                VALUES (100, 10, '2x = 6, x = ?', '["1","2","3","4"]', '3')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_attempts (
                    id, student_id, lesson_id, score, total_questions, answers_json, attempted_at, sync_event_id
                )
                VALUES (20, 'stu-1', 1, 1, 1, '{"100":"3"}', '2026-12-21T11:00:00Z', 'ev-quiz-1')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct)
                VALUES (20, 100, '3', 1)
                """
            )
            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id, client_timestamp, sync_status
                )
                VALUES ('ev-act-1', 'stu-1', 'lesson_viewed', 'lesson', '2', '2026-12-22T09:30:00Z', 'synced')
                """
            )
            conn.execute(
                """
                INSERT INTO study_plans (id, student_id, title, start_date, end_date, target_lessons, target_study_minutes)
                VALUES (30, 'stu-1', 'Winter Prep', '2026-12-01', '2026-12-31', 5, 180)
                """
            )
            conn.execute(
                """
                INSERT INTO study_sessions (
                    id, student_id, plan_id, lesson_id, subject_or_topic, scheduled_date, start_time,
                    planned_duration_minutes, status, completed_at, actual_study_minutes
                )
                VALUES (
                    40, 'stu-1', 30, 2, 'Science', '2026-12-23', '16:00',
                    45, 'completed', '2026-12-23T16:45:00Z', 40
                )
                """
            )
            conn.execute(
                """
                INSERT INTO study_goals (id, student_id, plan_id)
                VALUES (50, 'stu-1', 30)
                """
            )
            conn.execute(
                """
                INSERT INTO learning_goal_milestones (
                    id, goal_id, student_id, title, target_value, current_value, is_completed, completed_at
                )
                VALUES (60, 50, 'stu-1', 'Solve 10 problems', 10, 10, 1, '2026-12-24T12:00:00Z')
                """
            )
            conn.execute(
                """
                INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id, updated_at)
                VALUES ('stu-1', 1, 'Balance Method', 'Keep both sides equal', 'en', 'ev-note-1', '2026-12-25T08:00:00Z')
                """
            )
            # Another student's record to verify isolation
            conn.execute(
                """
                INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id, updated_at)
                VALUES ('stu-other', 2, 'Private Note', 'Other student', 'en', 'ev-note-other', '2026-12-25T08:00:00Z')
                """
            )
            conn.commit()
        finally:
            conn.close()

    def test_supported_types_and_unified_query(self):
        types = list_supported_evidence_types()
        self.assertEqual(len(types), 7)

        res = query_learner_evidence(self.db_path, "stu-1", page=1, limit=20)
        self.assertEqual(res["pagination"]["total_records"], 6)
        evidence_ids = [item["evidence_id"] for item in res["evidence"]]
        self.assertEqual(len(evidence_ids), len(set(evidence_ids)))
        self.assertTrue(all(item["student_id"] == "stu-1" for item in res["evidence"]))

        # Ensure quiz answer keys are never exposed
        quiz_items = [item for item in res["evidence"] if item["evidence_type"] == "quiz_attempt"]
        self.assertEqual(len(quiz_items), 1)
        self.assertNotIn("correct_option", str(quiz_items[0]))
        self.assertEqual(quiz_items[0]["metadata"]["correct_responses"], 1)

    def test_filters_pagination_and_sorting(self):
        by_subject = query_learner_evidence(self.db_path, "stu-1", subject="Science")
        self.assertEqual(by_subject["pagination"]["total_records"], 2)

        by_lesson = query_learner_evidence(self.db_path, "stu-1", lesson_id=1)
        self.assertEqual(by_lesson["pagination"]["total_records"], 3)

        by_date = query_learner_evidence(
            self.db_path, "stu-1", start_date="2026-12-22", end_date="2026-12-24", sort_order="asc"
        )
        self.assertEqual(by_date["pagination"]["total_records"], 3)
        self.assertEqual(by_date["evidence"][0]["evidence_type"], "activity_event")
        self.assertEqual(by_date["evidence"][-1]["evidence_type"], "goal_milestone")

        page_1 = query_learner_evidence(self.db_path, "stu-1", page=1, limit=2)
        page_2 = query_learner_evidence(self.db_path, "stu-1", page=2, limit=2)
        self.assertTrue(page_1["pagination"]["has_next"])
        self.assertTrue(page_2["pagination"]["has_previous"])
        self.assertNotEqual(page_1["evidence"][0]["evidence_id"], page_2["evidence"][0]["evidence_id"])

    def test_summary_history_topics_and_empty_student(self):
        summary = get_learner_evidence_summary(self.db_path, "stu-1", include_recommendations=True)
        self.assertTrue(summary["has_evidence"])
        self.assertEqual(summary["completion_summary"]["completed_lessons"], 1)
        self.assertEqual(summary["quiz_summary"]["attempts_count"], 1)
        self.assertEqual(summary["quiz_summary"]["average_score_percent"], 100.0)
        self.assertEqual(summary["study_time_minutes"], 40)

        history = get_learner_evidence_history(self.db_path, "stu-1", sort_order="desc")
        self.assertIsNotNone(history["timeline_span"]["latest_item_at"])

        topics = get_learner_evidence_by_topic(self.db_path, "stu-1")
        self.assertGreaterEqual(topics["topic_count"], 2)

        empty_summary = get_learner_evidence_summary(self.db_path, "stu-missing", include_recommendations=False)
        self.assertFalse(empty_summary["has_evidence"])
        self.assertEqual(empty_summary["total_evidence_count"], 0)

    def test_invalid_filters_raise_error(self):
        with self.assertRaises(LearnerEvidenceError):
            query_learner_evidence(self.db_path, "stu-1", evidence_type="unknown_type")
        with self.assertRaises(LearnerEvidenceError):
            query_learner_evidence(self.db_path, "stu-1", start_date="2026-12-25", end_date="2026-12-20")
        with self.assertRaises(LearnerEvidenceError):
            query_learner_evidence(self.db_path, "stu-1", lesson_id=-5)


if __name__ == "__main__":
    unittest.main()
