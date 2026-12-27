"""Unit tests for Round 7 Learner Evidence Timeline and Progress Intelligence Service."""

import os
import tempfile
import unittest

from database import get_db_connection, init_db
from services.learner_evidence_service import LearnerEvidenceError
from services.learner_timeline_service import (
    build_learner_timeline,
    compare_learner_progress_periods,
    compute_learning_consistency,
    get_learner_progress_summary,
    get_topic_learning_history,
)


class TestLearnerTimelineService(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "timeline.db")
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
                VALUES (1, 'MATH-01', 'Mathematics', 'Class 8', 'Linear Equations', 'Body')
                """
            )
            conn.execute(
                """
                INSERT INTO learning_progress (
                    student_id, lesson_id, status, completion_percent, last_accessed_at, sync_event_id
                )
                VALUES ('stu-1', 1, 'completed', 100, '2026-12-10T10:00:00Z', 'tl-prog-1')
                """
            )
            conn.execute(
                """
                INSERT INTO quiz_attempts (
                    id, student_id, lesson_id, score, total_questions, attempted_at, sync_event_id
                )
                VALUES
                    (1, 'stu-1', 1, 2, 4, '2026-12-11T10:00:00Z', 'tl-quiz-1'),
                    (2, 'stu-1', 1, 4, 4, '2026-12-18T10:00:00Z', 'tl-quiz-2')
                """
            )
            conn.execute(
                """
                INSERT INTO study_plans (id, student_id, title, start_date, end_date, target_lessons, target_study_minutes)
                VALUES (1, 'stu-1', 'Math Plan', '2026-12-01', '2026-12-31', 5, 180)
                """
            )
            conn.execute(
                """
                INSERT INTO study_sessions (
                    id, student_id, plan_id, lesson_id, subject_or_topic, scheduled_date, start_time,
                    planned_duration_minutes, status, completed_at, actual_study_minutes
                )
                VALUES (
                    1, 'stu-1', 1, 1, 'Mathematics', '2026-12-19', '15:00',
                    30, 'completed', '2026-12-19T15:30:00Z', 30
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def test_timeline_daily_grouping_and_empty_history(self):
        tl = build_learner_timeline(self.db_path, "stu-1", page=1, limit=10, sort_order="desc")
        self.assertEqual(tl["pagination"]["total_records"], 4)
        self.assertEqual(len(tl["daily_groups"]), 4)
        self.assertEqual(tl["daily_groups"][0]["date"], "2026-12-19")

        empty_tl = build_learner_timeline(self.db_path, "stu-missing")
        self.assertEqual(empty_tl["pagination"]["total_records"], 0)
        self.assertIsNone(empty_tl["timeline_span"]["latest_event_at"])

        empty_cons = compute_learning_consistency([])
        self.assertFalse(empty_cons["has_recorded_activity"])
        self.assertEqual(empty_cons["data_status"], "no_recorded_activity")

    def test_summary_consistency_and_topic_history_deltas(self):
        summary = get_learner_progress_summary(
            self.db_path, "stu-1", start_date="2026-12-10", end_date="2026-12-19"
        )
        self.assertEqual(summary["lessons_completed"], 1)
        self.assertEqual(summary["quizzes_attempted"], 2)
        self.assertEqual(summary["average_quiz_score_percent"], 75.0)
        self.assertEqual(summary["study_time_minutes"], 30)
        self.assertEqual(summary["consistency"]["active_learning_days"], 4)
        self.assertEqual(summary["consistency"]["longest_streak_days"], 2)
        self.assertEqual(summary["consistency"]["longest_inactivity_gap_days"], 6)
        self.assertEqual(len(summary["consistency"]["inactivity_periods"]), 1)

        topics = get_topic_learning_history(self.db_path, "stu-1", subject="Mathematics")
        self.assertEqual(topics["topic_count"], 1)
        t0 = topics["topics"][0]
        self.assertEqual(t0["first_quiz_score_percent"], 50.0)
        self.assertEqual(t0["latest_quiz_score_percent"], 100.0)
        self.assertEqual(t0["quiz_score_delta"], 50.0)
        self.assertEqual(t0["strength_classification"], "developing")

    def test_period_comparison_and_validation(self):
        comp = compare_learner_progress_periods(
            self.db_path,
            "stu-1",
            start_date="2026-12-15",
            end_date="2026-12-21",
        )
        self.assertEqual(comp["current_period"]["quizzes_attempted"], 1)
        self.assertEqual(comp["previous_period"]["quizzes_attempted"], 1)
        self.assertEqual(comp["deltas"]["average_quiz_score_delta"], 50.0)
        self.assertEqual(comp["deltas"]["study_time_minutes_delta"], 30)

        with self.assertRaises(LearnerEvidenceError):
            compare_learner_progress_periods(self.db_path, "stu-1", start_date="2026-12-15")


if __name__ == "__main__":
    unittest.main()
