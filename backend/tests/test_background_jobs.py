"""Unit and API tests for Round 8 Background Job Engine and Admin Monitoring."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from services.background_job_service import (
    BackgroundJobError,
    enqueue_job,
    execute_job,
    recover_stalled_jobs,
    retry_job,
)
from tests.auth_test_helper import provision_and_login


class TestBackgroundJobsAndMonitoring(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "jobs.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "test-internal-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO revision_schedule (
                    student_id, topic, topic_key, subject, scheduled_date, status
                )
                VALUES ('stu-1', 'Algebra', 'topic:algebra', 'Mathematics', '2026-12-01', 'scheduled')
                """
            )
            conn.commit()
        finally:
            conn.close()

        self.admin_headers = provision_and_login(self.app, student_id="admin-1", role="admin")["headers"]
        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_job_enqueue_idempotency_execution_retry_and_recovery(self):
        job, created = enqueue_job(
            self.db_path,
            job_type="notification_sync",
            student_id="stu-1",
            payload={"reference_date": "2026-12-10"},
            idempotency_key="job-notif-1",
        )
        self.assertTrue(created)
        self.assertEqual(job["status"], "queued")

        replay, created_replay = enqueue_job(
            self.db_path,
            job_type="notification_sync",
            student_id="stu-1",
            idempotency_key="job-notif-1",
        )
        self.assertFalse(created_replay)
        self.assertEqual(replay["id"], job["id"])

        done, already = execute_job(self.db_path, job["id"])
        self.assertFalse(already)
        self.assertEqual(done["status"], "completed")
        self.assertEqual(done["result"]["created_count"], 1)

        # Duplicate execution on completed job returns already_completed=True safely
        done2, already2 = execute_job(self.db_path, job["id"])
        self.assertTrue(already2)
        self.assertEqual(done2["status"], "completed")

        # Simulated failure -> retry -> max_attempts check
        fail_job, _ = enqueue_job(
            self.db_path,
            job_type="evidence_quality_scan",
            student_id="stu-1",
            payload={"simulate_failure": True, "failure_reason": "transient error"},
            max_attempts=1,
        )
        failed, _ = execute_job(self.db_path, fail_job["id"])
        self.assertEqual(failed["status"], "failed")
        with self.assertRaises(BackgroundJobError) as retry_err:
            retry_job(self.db_path, fail_job["id"])
        self.assertEqual(retry_err.exception.status_code, 409)

        # Stalled running job recovery
        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO background_jobs (job_type, student_id, status, attempts, max_attempts)
                VALUES ('study_plan_analytics', 'stu-1', 'running', 1, 3)
                """
            )
            conn.commit()
        finally:
            conn.close()

        rec = recover_stalled_jobs(self.db_path)
        self.assertEqual(rec["recovered_to_queued"], 1)

    def test_job_and_monitoring_api_rbac(self):
        self.assertEqual(self.client.get("/api/v1/jobs").status_code, 401)
        self.assertEqual(self.client.get("/api/v1/jobs", headers=self.stu1_headers).status_code, 403)
        self.assertEqual(
            self.client.get("/api/v1/admin/monitoring", headers=self.stu1_headers).status_code,
            403,
        )

        enq = self.client.post(
            "/api/v1/jobs",
            json={"job_type": "evidence_quality_scan", "student_id": "stu-1", "idempotency_key": "api-j-1"},
            headers=self.admin_headers,
        )
        self.assertEqual(enq.status_code, 201)
        jid = enq.get_json()["job"]["id"]

        exe = self.client.post(
            f"/api/v1/jobs/{jid}/execute",
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(exe.status_code, 200)
        self.assertEqual(exe.get_json()["job"]["status"], "completed")

        mon = self.client.get("/api/v1/admin/monitoring", headers=self.admin_headers)
        self.assertEqual(mon.status_code, 200)
        body = mon.get_json()
        self.assertEqual(body["jobs"]["counts_by_status"]["completed"], 1)
        self.assertIn("database", body)
        self.assertIn("sync", body)
        self.assertIn("evidence", body)


if __name__ == "__main__":
    unittest.main()
