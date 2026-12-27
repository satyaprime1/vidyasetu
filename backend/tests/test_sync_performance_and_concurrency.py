"""Advanced tests for sync performance, batch limits, concurrency, and insights."""

import os
import tempfile
import threading
import unittest
from app import create_app
from database import get_db_connection
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestSyncPerformanceAndConcurrency(unittest.TestCase):
    """Verify optimized /api/sync, SQLite WAL/indexes, and /api/insights."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_sync_adv.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "MAX_SYNC_BATCH_SIZE": 600,
            }
        )
        self.client = make_authenticated_client(self.app)
        self._seed_lessons()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_lessons(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                for i in range(1, 6):
                    conn.execute(
                        "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                        "VALUES (?, 'Science', 'Class 8', ?, 'Content');",
                        (f"SCI-8-0{i}", f"Lesson {i}"),
                    )
        finally:
            conn.close()

    def test_large_batch_and_insights_correctness_after_sync(self):
        events = [
            {
                "event_id": f"lg_{i}",
                "event_type": "lesson_progress",
                "entity_type": "learning_progress",
                "entity_id": str((i % 5) + 1),
                "payload": {
                    "lesson_id": (i % 5) + 1,
                    "status": "completed" if (i % 5) < 3 else "in_progress",
                    "completion_percent": 100 if (i % 5) < 3 else 30,
                },
                "client_timestamp": "2026-12-26T10:00:00Z",
            }
            for i in range(500)
        ]
        res = self.client.post(
            "/api/sync", json={"student_id": "stu_bulk", "events": events}
        )
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(len(body["applied_event_ids"]), 500)
        self.assertEqual(body["skipped_duplicate_ids"], [])

        # Verify insights reflect synced state accurately (lessons 1,2,3 completed; 4,5 in_progress at 30%)
        insights = self.client.get("/api/insights?student_id=stu_bulk")
        self.assertEqual(insights.status_code, 200)
        ib = insights.get_json()
        self.assertEqual(ib["completed_lessons"], 3)
        self.assertEqual(ib["total_lessons"], 5)
        self.assertEqual(len(ib["topics_requiring_revision"]), 2)

    def test_duplicate_events_within_same_batch_and_repeated_batches(self):
        events = [
            {
                "event_id": "dup_same_1",
                "event_type": "activity",
                "entity_type": "activity",
                "entity_id": "1",
                "payload": {"step": 1},
                "client_timestamp": "2026-12-26T10:00:00Z",
            },
            {
                "event_id": "dup_same_1",
                "event_type": "activity",
                "entity_type": "activity",
                "entity_id": "1",
                "payload": {"step": 1},
                "client_timestamp": "2026-12-26T10:00:00Z",
            },
        ]
        res1 = self.client.post("/api/sync", json={"student_id": "stu_dup", "events": events})
        self.assertEqual(res1.status_code, 200)
        b1 = res1.get_json()
        self.assertEqual(b1["applied_event_ids"], ["dup_same_1"])
        self.assertEqual(b1["skipped_duplicate_ids"], ["dup_same_1"])

        res2 = self.client.post("/api/sync", json={"student_id": "stu_dup", "events": events})
        self.assertEqual(res2.status_code, 200)
        b2 = res2.get_json()
        self.assertEqual(b2["applied_event_ids"], [])
        self.assertEqual(b2["skipped_duplicate_ids"], ["dup_same_1", "dup_same_1"])

    def test_batch_size_limit_returns_413(self):
        events = [
            {
                "event_id": f"over_{i}",
                "event_type": "activity",
                "entity_type": "activity",
                "entity_id": "1",
                "payload": {},
                "client_timestamp": "2026-12-26T10:00:00Z",
            }
            for i in range(601)
        ]
        res = self.client.post("/api/sync", json={"student_id": "stu_lim", "events": events})
        self.assertEqual(res.status_code, 413)
        self.assertEqual(res.get_json()["status"], "error")

    def test_mixed_valid_invalid_and_rollback_safety(self):
        events = [
            {
                "event_id": "mix_ok",
                "event_type": "note_created",
                "entity_type": "notes",
                "entity_id": "1",
                "payload": {"lesson_id": 1, "title": "Note 1", "body": "Body 1", "language": "en"},
                "client_timestamp": "2026-12-26T10:00:00Z",
            },
            {
                "event_id": "mix_bad_lesson",
                "event_type": "note_created",
                "entity_type": "notes",
                "entity_id": "999",
                "payload": {"lesson_id": 999, "title": "Bad", "body": "Bad"},
                "client_timestamp": "2026-12-26T10:01:00Z",
            },
            {"event_id": "", "entity_type": "activity"},
        ]
        res = self.client.post("/api/sync", json={"student_id": "stu_mix", "events": events})
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "partial")
        self.assertEqual(body["applied_event_ids"], ["mix_ok"])
        self.assertEqual(len(body["rejected_events"]), 2)

        conn = get_db_connection(self.db_path)
        try:
            cnt = conn.execute("SELECT COUNT(*) AS c FROM activity_events;").fetchone()["c"]
            self.assertEqual(cnt, 1)
        finally:
            conn.close()

    def test_concurrent_sync_requests_preserve_consistency(self):
        errors = []
        results = []

        def worker(worker_id):
            try:
                client = AuthenticatedTestClient(self.app.test_client(), self.client._token)
                batch = [
                    {
                        "event_id": f"conc_shared_{i}" if i < 5 else f"conc_w{worker_id}_{i}",
                        "event_type": "activity",
                        "entity_type": "activity",
                        "entity_id": str(i),
                        "payload": {"worker": worker_id},
                        "client_timestamp": "2026-12-26T10:00:00Z",
                    }
                    for i in range(25)
                ]
                res = client.post(
                    "/api/sync",
                    json={"student_id": f"stu_c_{worker_id}", "events": batch},
                )
                results.append((res.status_code, res.get_json()))
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(w,)) for w in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        self.assertTrue(all(code == 200 for code, _ in results))
        total_applied = sum(len(body["applied_event_ids"]) for _, body in results)
        # 5 shared events + 4 * 20 unique events = 85 unique events total
        self.assertEqual(total_applied, 85)

    def test_sync_database_exception_returns_500(self):
        os.remove(self.db_path)
        res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_err",
                "events": [
                    {
                        "event_id": "err_1",
                        "event_type": "activity",
                        "entity_type": "activity",
                        "entity_id": "1",
                        "payload": {},
                        "client_timestamp": "2026-12-26T10:00:00Z",
                    }
                ],
            },
        )
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.get_json()["status"], "error")

    def test_wal_mode_and_insights_covering_index_enabled(self):
        conn = get_db_connection(self.db_path)
        try:
            mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            indexes = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='learning_progress';"
                ).fetchall()
            }
        finally:
            conn.close()
        self.assertEqual(mode.lower(), "wal")
        self.assertIn("idx_learning_progress_insights", indexes)


if __name__ == "__main__":
    unittest.main()
