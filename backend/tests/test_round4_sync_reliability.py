"""Round 4 tests for durable event lifecycle, retries, conflicts, and acknowledgements."""

import os
import tempfile
import threading
import unittest
from app import create_app
from database import db_session, db_transaction
from services.event_lifecycle import (
    can_transition,
    recover_stuck_processing_events,
    validate_transition,
)
from services.sync_reliability import upsert_retryable_event
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestRound4SyncReliability(unittest.TestCase):
    """Verify Round 4 per-event lifecycle, retry bounds, recovery, and ownership."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r4_sync.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "MAX_SYNC_EVENT_RETRIES": 3,
                "RATE_LIMIT_ENABLED": False,
            }
        )
        self.client = make_authenticated_client(self.app)
        with db_transaction(self.db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_state_machine_transitions(self):
        self.assertTrue(can_transition("pending", "processing"))
        self.assertTrue(can_transition("processing", "processed"))
        self.assertTrue(can_transition("retryable", "processed"))
        self.assertFalse(can_transition("rejected", "processed"))
        with self.assertRaises(ValueError):
            validate_transition("rejected", "processed")

    def test_per_event_results_and_status_lookup(self):
        res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_r4",
                "events": [
                    {
                        "event_id": "r4_ok_1",
                        "event_type": "lesson_progress",
                        "entity_type": "learning_progress",
                        "entity_id": "1",
                        "payload": {"lesson_id": 1, "status": "completed", "completion_percent": 100},
                        "client_timestamp": "2026-12-27T04:00:00Z",
                    },
                    {
                        "event_id": "r4_bad_1",
                        "event_type": "lesson_progress",
                        "entity_type": "learning_progress",
                        "entity_id": "999",
                        "payload": {"lesson_id": 999, "status": "completed", "completion_percent": 100},
                        "client_timestamp": "2026-12-27T04:00:00Z",
                    },
                ],
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "partial")
        results_by_id = {r["event_id"]: r for r in body["event_results"]}
        self.assertTrue(results_by_id["r4_ok_1"]["newly_processed"])
        self.assertEqual(results_by_id["r4_ok_1"]["lifecycle_state"], "processed")
        self.assertEqual(results_by_id["r4_bad_1"]["lifecycle_state"], "rejected")
        self.assertFalse(results_by_id["r4_bad_1"]["retryable"])

        # Inspect persistent metadata via GET /api/sync/events/<event_id>
        status_res = self.client.get("/api/sync/events/r4_ok_1?student_id=stu_r4")
        self.assertEqual(status_res.status_code, 200)
        ev = status_res.get_json()["event"]
        self.assertEqual(ev["lifecycle_state"], "processed")
        self.assertEqual(ev["processing_attempts"], 1)
        self.assertIsNotNone(ev["payload_hash"])
        self.assertIsNotNone(ev["processed_at"])

        # Cross-student status lookup forbidden (403)
        forbid = self.client.get("/api/sync/events/r4_ok_1?student_id=other_stu")
        self.assertEqual(forbid.status_code, 403)

    def test_retryable_event_recovery_and_bounded_retries(self):
        # Seed a retryable event (attempt 1 of 3)
        with db_transaction(self.db_path, immediate=True) as conn:
            state, attempts, can_retry = upsert_retryable_event(
                conn,
                "r4_retry_1",
                "stu_r4",
                "lesson_progress",
                "learning_progress",
                "1",
                {"lesson_id": 1, "status": "completed", "completion_percent": 100},
                "dummy_hash",
                "2026-12-27T04:00:00Z",
                "2026-12-27T04:00:00Z",
                "TRANSIENT_DB_ERROR",
                max_retries=3,
            )
            self.assertEqual(state, "retryable")
            self.assertEqual(attempts, 1)
            self.assertTrue(can_retry)

        # Retry via POST /api/sync -> transitions retryable -> processed
        retry_res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_r4",
                "events": [
                    {
                        "event_id": "r4_retry_1",
                        "event_type": "lesson_progress",
                        "entity_type": "learning_progress",
                        "entity_id": "1",
                        "payload": {"lesson_id": 1, "status": "completed", "completion_percent": 100},
                        "client_timestamp": "2026-12-27T04:00:00Z",
                    }
                ],
            },
        )
        self.assertEqual(retry_res.status_code, 200)
        rb = retry_res.get_json()
        self.assertEqual(rb["applied_event_ids"], ["r4_retry_1"])
        self.assertEqual(rb["event_results"][0]["lifecycle_state"], "processed")
        self.assertEqual(rb["event_results"][0]["attempts"], 2)

        # Exhaust retries -> permanently rejected
        with db_transaction(self.db_path, immediate=True) as conn:
            for _ in range(3):
                state, attempts, can_retry = upsert_retryable_event(
                    conn,
                    "r4_exhaust_1",
                    "stu_r4",
                    "activity",
                    "activity",
                    "1",
                    {},
                    "h",
                    "2026-12-27T04:00:00Z",
                    "2026-12-27T04:00:00Z",
                    "TRANSIENT_DB_ERROR",
                    max_retries=3,
                )
            self.assertEqual(state, "rejected")
            self.assertFalse(can_retry)

    def test_recover_stuck_processing_events_and_cross_student_conflict(self):
        with db_transaction(self.db_path, immediate=True) as conn:
            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id,
                    payload_json, client_timestamp, sync_status, lifecycle_state, processing_attempts
                )
                VALUES ('stuck_1', 'stu_A', 'activity', 'activity', '1', '{}', '2026-12-27T04:00:00Z', 'pending', 'processing', 1);
                """
            )
            recovered = recover_stuck_processing_events(conn, max_retries=3)
            self.assertEqual(recovered, 1)

        with db_session(self.db_path) as conn:
            row = conn.execute(
                "SELECT lifecycle_state, last_error_code FROM activity_events WHERE event_id = 'stuck_1';"
            ).fetchone()
            self.assertEqual(row["lifecycle_state"], "retryable")
            self.assertEqual(row["last_error_code"], "INTERRUPTED_REQUEST")

        # Student B submitting stu_A's event_id -> conflict
        conf = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_B",
                "events": [
                    {
                        "event_id": "stuck_1",
                        "event_type": "activity",
                        "entity_type": "activity",
                        "entity_id": "1",
                        "payload": {},
                        "client_timestamp": "2026-12-27T04:00:00Z",
                    }
                ],
            },
        )
        self.assertEqual(conf.status_code, 200)
        self.assertEqual(conf.get_json()["conflicts"][0]["reason"], "event_id belongs to another student")

    def test_simultaneous_identical_and_conflicting_events(self):
        applied = []
        conflicts = []
        lock = threading.Lock()

        def worker(payload_val):
            c = AuthenticatedTestClient(self.app.test_client(), self.client._token)
            res = c.post(
                "/api/sync",
                json={
                    "student_id": "stu_sim",
                    "events": [
                        {
                            "event_id": "sim_shared",
                            "event_type": "activity",
                            "entity_type": "activity",
                            "entity_id": "1",
                            "payload": {"v": payload_val},
                            "client_timestamp": "2026-12-27T04:00:00Z",
                        }
                    ],
                },
            )
            b = res.get_json()
            with lock:
                applied.extend(b["applied_event_ids"])
                conflicts.extend(b["conflicts"])

        t1 = threading.Thread(target=worker, args=(1,))
        t2 = threading.Thread(target=worker, args=(2,))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        self.assertEqual(len(applied), 1)
        self.assertEqual(len(conflicts), 1)


if __name__ == "__main__":
    unittest.main()
