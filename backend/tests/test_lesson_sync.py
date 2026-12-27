"""Tests for offline lesson content versioning and incremental sync engine."""

import os
import sqlite3
import tempfile
import unittest
from app import create_app
from database import get_db_connection, init_db
from services.lesson_sync import compute_lesson_content_hash
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestLessonSyncEngine(unittest.TestCase):
    """Verify manifest, incremental changes, triggers, hashing, and edge cases."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_lesson_sync.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "DEFAULT_LESSON_SYNC_LIMIT": 100,
                "MAX_LESSON_SYNC_LIMIT": 500,
            }
        )
        self.client = make_authenticated_client(self.app)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _insert_lesson(self, code, title, content_en="English content", content_te=None):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                cur = conn.execute(
                    """
                    INSERT INTO lessons (lesson_code, subject, grade, title, content_en, content_te)
                    VALUES (?, 'Science', 'Class 8', ?, ?, ?);
                    """,
                    (code, title, content_en, content_te),
                )
                return cur.lastrowid
        finally:
            conn.close()

    def test_empty_database_manifest_and_changes(self):
        m_res = self.client.get("/api/sync/lessons/manifest")
        self.assertEqual(m_res.status_code, 200)
        mb = m_res.get_json()
        self.assertTrue(mb["success"])
        self.assertEqual(mb["current_version"], 0)
        self.assertEqual(mb["total_lessons"], 0)
        self.assertIn("generated_at", mb)

        c_res = self.client.get("/api/sync/lessons/changes?since_version=0")
        self.assertEqual(c_res.status_code, 200)
        cb = c_res.get_json()
        self.assertTrue(cb["success"])
        self.assertEqual(cb["changes"], [])
        self.assertEqual(cb["next_cursor"], 0)
        self.assertEqual(cb["current_version"], 0)
        self.assertFalse(cb["has_more"])

    def test_insert_update_delete_triggers_and_incremental_sync(self):
        l1 = self._insert_lesson("SCI-8-01", "Force and Pressure", "Force is push/pull", "బలం")
        l2 = self._insert_lesson("SCI-8-02", "Friction", "Friction opposes motion")

        # Initial full sync
        res1 = self.client.get("/api/sync/lessons/changes?since_version=0&limit=100")
        self.assertEqual(res1.status_code, 200)
        b1 = res1.get_json()
        self.assertEqual(len(b1["changes"]), 2)
        self.assertEqual(b1["next_cursor"], 2)
        self.assertEqual(b1["current_version"], 2)
        self.assertFalse(b1["has_more"])
        self.assertEqual(b1["changes"][0]["operation"], "upsert")
        self.assertEqual(len(b1["changes"][0]["content_hash"]), 64)
        self.assertEqual(b1["changes"][0]["lesson"]["title"], "Force and Pressure")

        # No changes when re-polling from next_cursor
        no_chg = self.client.get(f"/api/sync/lessons/changes?since_version={b1['next_cursor']}")
        self.assertEqual(no_chg.get_json()["changes"], [])
        self.assertEqual(no_chg.get_json()["next_cursor"], 2)

        # Update l1 and delete l2
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    "UPDATE lessons SET content_en = 'Updated force content', version = 2 WHERE id = ?;",
                    (l1,),
                )
                conn.execute("DELETE FROM lessons WHERE id = ?;", (l2,))
        finally:
            conn.close()

        res2 = self.client.get(f"/api/sync/lessons/changes?since_version={b1['next_cursor']}")
        self.assertEqual(res2.status_code, 200)
        b2 = res2.get_json()
        self.assertEqual(len(b2["changes"]), 2)
        self.assertEqual(b2["changes"][0]["lesson_id"], l1)
        self.assertEqual(b2["changes"][0]["operation"], "upsert")
        self.assertEqual(b2["changes"][0]["lesson"]["content_en"], "Updated force content")
        self.assertNotEqual(
            b2["changes"][0]["content_hash"], b1["changes"][0]["content_hash"]
        )

        self.assertEqual(b2["changes"][1]["lesson_id"], l2)
        self.assertEqual(b2["changes"][1]["operation"], "delete")
        self.assertIsNone(b2["changes"][1]["content_hash"])
        self.assertNotIn("lesson", b2["changes"][1])
        self.assertEqual(b2["next_cursor"], 4)

        # Manifest reflects 1 remaining lesson and current_version=4
        manifest = self.client.get("/api/sync/lessons/manifest").get_json()
        self.assertEqual(manifest["total_lessons"], 1)
        self.assertEqual(manifest["current_version"], 4)

    def test_deterministic_content_hash(self):
        base = {
            "lesson_code": "M-1",
            "subject": "Math",
            "grade": "Class 8",
            "title": "Algebra",
            "telugu_title": "బీజగణితం",
            "summary": "Intro",
            "content_en": "Variables",
            "content_te": "చరరాశులు",
            "version": 1,
        }
        same_diff_order = dict(reversed(list(base.items())))
        self.assertEqual(
            compute_lesson_content_hash(base),
            compute_lesson_content_hash(same_diff_order),
        )
        modified = dict(base, content_en="Linear Variables")
        self.assertNotEqual(
            compute_lesson_content_hash(base),
            compute_lesson_content_hash(modified),
        )

    def test_pagination_and_large_catalog_cursor_convergence(self):
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.executemany(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES (?, 'Science', 'Class 8', ?, 'Body');",
                    [(f"C-{i}", f"Lesson {i}") for i in range(1, 151)],
                )
        finally:
            conn.close()

        cursor = 0
        collected_ids = []
        pages = 0
        while True:
            res = self.client.get(f"/api/sync/lessons/changes?since_version={cursor}&limit=50")
            self.assertEqual(res.status_code, 200)
            body = res.get_json()
            pages += 1
            collected_ids.extend(c["lesson_id"] for c in body["changes"])
            cursor = body["next_cursor"]
            if not body["has_more"]:
                break

        self.assertEqual(pages, 3)
        self.assertEqual(len(collected_ids), 150)
        self.assertEqual(len(set(collected_ids)), 150)

    def test_multiple_changes_to_same_lesson_converge_safely(self):
        lid = self._insert_lesson("SCI-1", "V1", "Body 1")
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute("UPDATE lessons SET content_en = 'Body 2' WHERE id = ?;", (lid,))
                conn.execute("DELETE FROM lessons WHERE id = ?;", (lid,))
        finally:
            conn.close()

        res = self.client.get("/api/sync/lessons/changes?since_version=0&limit=10")
        self.assertEqual(res.status_code, 200)
        changes = res.get_json()["changes"]
        self.assertEqual(len(changes), 3)
        # All 3 entries resolve cleanly to final 'delete' state without null-lesson crash
        self.assertEqual(changes[-1]["operation"], "delete")
        self.assertEqual(changes[0]["operation"], "delete")

    def test_invalid_cursors_and_limits(self):
        for bad_cursor in ("-1", "abc", "", "1.5"):
            res = self.client.get(f"/api/sync/lessons/changes?since_version={bad_cursor}")
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.get_json()["status"], "error")

        for bad_limit in ("0", "-10", "xyz", "", "501"):
            res = self.client.get(f"/api/sync/lessons/changes?limit={bad_limit}")
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.get_json()["status"], "error")

        bad_param = self.client.get("/api/sync/lessons/changes?extra=1")
        self.assertEqual(bad_param.status_code, 400)

    def test_repeated_migration_is_idempotent(self):
        # Simulate pre-existing lesson inserted while trigger temporarily absent
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute("DROP TRIGGER IF EXISTS trg_lessons_after_insert;")
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('PRE-1', 'Math', 'Class 8', 'Pre-existing', 'Body');"
                )
        finally:
            conn.close()

        # Re-run init_db twice; backfill should create exactly 1 change log row
        init_db(self.db_path)
        init_db(self.db_path)

        conn = get_db_connection(self.db_path)
        try:
            count = conn.execute("SELECT COUNT(*) AS c FROM lesson_change_log;").fetchone()["c"]
            self.assertEqual(count, 1)
        finally:
            conn.close()

    def test_database_error_returns_500_without_leaking_trace(self):
        os.remove(self.db_path)
        m_res = self.client.get("/api/sync/lessons/manifest")
        self.assertEqual(m_res.status_code, 500)
        self.assertNotIn("Traceback", m_res.get_json()["message"])

        c_res = self.client.get("/api/sync/lessons/changes")
        self.assertEqual(c_res.status_code, 500)
        self.assertNotIn("Traceback", c_res.get_json()["message"])

    def test_existing_post_sync_still_works_alongside_lesson_sync(self):
        lid = self._insert_lesson("SCI-9", "Light", "Reflection of light")
        res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_1",
                "events": [
                    {
                        "event_id": "act_evt_1",
                        "event_type": "lesson_progress",
                        "entity_type": "learning_progress",
                        "entity_id": str(lid),
                        "payload": {"lesson_id": lid, "status": "completed", "completion_percent": 100},
                        "client_timestamp": "2026-12-27T01:00:00Z",
                    }
                ],
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["applied_event_ids"], ["act_evt_1"])


if __name__ == "__main__":
    unittest.main()
