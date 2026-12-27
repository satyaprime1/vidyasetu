"""Comprehensive unit and API tests for Round 7 Revision Scheduling, Plan Generator & Analytics."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from services.revision_scheduler_service import (
    RevisionSchedulerError,
    complete_revision,
    get_revision_history_and_frequency,
    get_revision_schedule,
    reschedule_revision,
    schedule_revision,
    update_revision_status,
)
from services.study_plan_analytics_service import get_study_plan_analytics
from services.study_plan_generator import generate_study_plan_proposal
from services.study_planner import StudyPlannerError
from tests.auth_test_helper import provision_and_login


class TestRevisionPlanningAndAnalytics(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "rev_plan.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en)
                VALUES
                    (1, 'MATH-01', 'Mathematics', 'Class 8', 'Linear Equations', 'Content 1'),
                    (2, 'SCI-01', 'Science', 'Class 8', 'Force and Pressure', 'Content 2'),
                    (3, 'SCI-02', 'Science', 'Class 8', 'Friction', 'Content 3')
                """
            )
            conn.commit()
        finally:
            conn.close()

        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]
        self.stu2_headers = provision_and_login(self.app, student_id="stu-2", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_revision_scheduler_lifecycle_idempotency_and_conflicts(self):
        rev1, created = schedule_revision(
            self.db_path,
            "stu-1",
            lesson_id=1,
            sync_event_id="rev-sync-1",
            reference_date="2026-12-01",
        )
        self.assertTrue(created)
        self.assertEqual(rev1["scheduled_date"], "2026-12-02")

        # Idempotent replay on sync_event_id
        replay, created_replay = schedule_revision(
            self.db_path,
            "stu-1",
            lesson_id=1,
            sync_event_id="rev-sync-1",
            reference_date="2026-12-01",
        )
        self.assertFalse(created_replay)
        self.assertEqual(replay["id"], rev1["id"])

        # Duplicate active revision for same topic/lesson rejected
        with self.assertRaises(RevisionSchedulerError) as dup_ctx:
            schedule_revision(self.db_path, "stu-1", lesson_id=1, reference_date="2026-12-01")
        self.assertEqual(dup_ctx.exception.status_code, 409)

        # Overdue classification
        overdue = get_revision_schedule(
            self.db_path, "stu-1", bucket="overdue", reference_date="2026-12-05"
        )
        self.assertEqual(overdue["pagination"]["total_records"], 1)

        # Complete & auto-schedule next interval (step 2 = +3 days)
        comp = complete_revision(
            self.db_path,
            rev1["id"],
            "stu-1",
            actual_duration_minutes=20,
            auto_schedule_next=True,
            reference_date="2026-12-05",
        )
        self.assertEqual(comp["revision"]["status"], "completed")
        self.assertEqual(comp["next_revision"]["interval_step"], 2)
        self.assertEqual(comp["next_revision"]["scheduled_date"], "2026-12-08")

        # Conflict: cannot reschedule a completed revision
        with self.assertRaises(RevisionSchedulerError) as resched_ctx:
            reschedule_revision(
                self.db_path, rev1["id"], "stu-1", new_date="2026-12-10", reference_date="2026-12-05"
            )
        self.assertEqual(resched_ctx.exception.status_code, 409)

        # Skip next revision and verify history/frequency
        skipped = update_revision_status(
            self.db_path, comp["next_revision"]["id"], "stu-1", status="skipped"
        )
        self.assertEqual(skipped["status"], "skipped")
        hist = get_revision_history_and_frequency(self.db_path, "stu-1")
        self.assertEqual(hist["total_records"], 2)
        self.assertEqual(hist["topic_frequency"][0]["completed_count"], 1)

    def test_study_plan_generator_and_analytics(self):
        # Empty analytics check
        empty_an = get_study_plan_analytics(self.db_path, "stu-empty")
        self.assertEqual(empty_an["data_status"], "no_available_data")

        # Preview with insufficient capacity (1 day * 30 min = 30 min < 3 lessons * 30 min)
        tight = generate_study_plan_proposal(
            self.db_path,
            "stu-1",
            title="Tight Plan",
            start_date="2026-12-10",
            end_date="2026-12-10",
            daily_study_minutes=30,
            session_duration_minutes=30,
            save=False,
        )
        self.assertTrue(tight["preview_only"])
        self.assertFalse(tight["fits_deadline"])
        self.assertEqual(tight["scheduled_count"], 1)
        self.assertEqual(tight["conflict_count"], 2)

        with self.assertRaises(StudyPlannerError):
            generate_study_plan_proposal(
                self.db_path,
                "stu-1",
                title="Tight Save",
                start_date="2026-12-10",
                end_date="2026-12-10",
                daily_study_minutes=30,
                session_duration_minutes=30,
                save=True,
            )

        # Save valid plan across 3 days
        saved = generate_study_plan_proposal(
            self.db_path,
            "stu-1",
            title="Winter Revision Plan",
            start_date="2026-12-10",
            end_date="2026-12-12",
            daily_study_minutes=60,
            session_duration_minutes=30,
            save=True,
        )
        self.assertFalse(saved["preview_only"])
        self.assertTrue(saved["fits_deadline"])
        self.assertIsNotNone(saved["saved_plan_id"])
        self.assertEqual(saved["scheduled_count"], 3)

        an = get_study_plan_analytics(self.db_path, "stu-1", reference_date="2026-12-15")
        self.assertEqual(an["data_status"], "zero_recorded_activity")
        self.assertEqual(an["study_plans"]["active"], 1)
        self.assertEqual(an["study_sessions"]["overdue_sessions"], 3)

    def test_revision_and_planning_api_endpoints(self):
        self.assertEqual(self.client.get("/api/v1/students/stu-1/revision-schedule").status_code, 401)
        self.assertEqual(
            self.client.get("/api/v1/students/stu-1/revision-schedule", headers=self.stu2_headers).status_code,
            403,
        )

        post_rev = self.client.post(
            "/api/v1/students/stu-1/revision-sessions",
            json={"lesson_id": 2, "reference_date": "2026-12-10"},
            headers=self.stu1_headers,
        )
        self.assertEqual(post_rev.status_code, 201)
        rev_id = post_rev.get_json()["revision"]["id"]

        patch_rev = self.client.patch(
            f"/api/v1/students/stu-1/revision-sessions/{rev_id}",
            json={"action": "complete", "actual_duration_minutes": 15, "reference_date": "2026-12-11"},
            headers=self.stu1_headers,
        )
        self.assertEqual(patch_rev.status_code, 200)
        self.assertEqual(patch_rev.get_json()["revision"]["status"], "completed")

        sched = self.client.get(
            "/api/v1/students/stu-1/revision-schedule?include_frequency=true",
            headers=self.stu1_headers,
        )
        self.assertEqual(sched.status_code, 200)
        self.assertIn("topic_frequency", sched.get_json())

        gen = self.client.post(
            "/api/v1/students/stu-1/study-plans/generate",
            json={
                "title": "API Preview Plan",
                "start_date": "2026-12-12",
                "end_date": "2026-12-16",
                "daily_study_minutes": 60,
                "save": False,
            },
            headers=self.stu1_headers,
        )
        self.assertEqual(gen.status_code, 200)
        self.assertTrue(gen.get_json()["plan_proposal"]["preview_only"])

        analytics = self.client.get(
            "/api/v1/students/stu-1/study-planning/analytics",
            headers=self.stu1_headers,
        )
        self.assertEqual(analytics.status_code, 200)
        self.assertEqual(analytics.get_json()["analytics"]["revisions"]["completed_revisions"], 1)


if __name__ == "__main__":
    unittest.main()
