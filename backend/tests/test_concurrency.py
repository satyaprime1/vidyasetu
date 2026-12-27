"""Concurrency tests for mixed SQLite reads and duplicate-event sync writes."""

import os
import tempfile
import threading
import unittest
from app import create_app
from database import db_transaction
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestSQLiteConcurrency(unittest.TestCase):
    """Verify concurrent reads and duplicate-event sync writes under WAL mode."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_concurrency.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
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

    def test_concurrent_reads_and_duplicate_sync_writes(self):
        errors = []
        write_applied = []
        lock = threading.Lock()

        def writer(idx):
            try:
                client = AuthenticatedTestClient(self.app.test_client(), self.client._token)
                res = client.post(
                    "/api/sync",
                    json={
                        "student_id": "stu_conc",
                        "events": [
                            {
                                "event_id": "shared_evt_only_once",
                                "event_type": "lesson_progress",
                                "entity_type": "learning_progress",
                                "entity_id": "1",
                                "payload": {
                                    "lesson_id": 1,
                                    "status": "completed",
                                    "completion_percent": 100,
                                },
                                "client_timestamp": "2026-12-27T01:00:00Z",
                            },
                            {
                                "event_id": f"unique_w_{idx}",
                                "event_type": "activity",
                                "entity_type": "activity",
                                "entity_id": "1",
                                "payload": {"w": idx},
                                "client_timestamp": "2026-12-27T01:01:00Z",
                            },
                        ],
                    },
                )
                if res.status_code != 200:
                    errors.append(f"Writer {idx} got {res.status_code}")
                else:
                    with lock:
                        write_applied.extend(res.get_json()["applied_event_ids"])
            except Exception as exc:
                errors.append(str(exc))

        def reader(idx):
            try:
                client = AuthenticatedTestClient(self.app.test_client(), self.client._token)
                r1 = client.get("/api/progress/stu_conc")
                r2 = client.get("/api/recommendations?student_id=stu_conc")
                if r1.status_code != 200 or r2.status_code != 200:
                    errors.append(f"Reader {idx} got {r1.status_code}/{r2.status_code}")
            except Exception as exc:
                errors.append(str(exc))

        threads = [threading.Thread(target=writer, args=(i,)) for i in range(4)]
        threads += [threading.Thread(target=reader, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        # shared_evt_only_once applied exactly once + 4 unique_w_i = 5 applied events
        self.assertEqual(write_applied.count("shared_evt_only_once"), 1)
        self.assertEqual(len(write_applied), 5)


if __name__ == "__main__":
    unittest.main()
