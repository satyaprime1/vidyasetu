"""Tests for Student Bilingual Study Notes API and Lesson Keyword Search."""

import os
import tempfile
import unittest
from app import create_app
from database import db_transaction
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class TestNotesAndLessonSearch(unittest.TestCase):
    """Verify /api/notes CRUD, ownership, idempotency, and GET /api/lessons?q=..."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_notes_search.db")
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
                "INSERT INTO lessons (lesson_code, subject, grade, title, telugu_title, summary, content_en) "
                "VALUES ('SCI-8-01', 'Science', 'Class 8', 'Force and Pressure', 'బలం మరియు పీడనం', 'Push or pull', 'Content');"
            )
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, summary, content_en) "
                "VALUES ('MATH-8-01', 'Mathematics', 'Class 8', '100% Algebra', 'Linear equations', 'Content');"
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_notes_crud_filtering_pagination_and_ownership(self):
        # Create bilingual and English notes
        c1 = self.client.post(
            "/api/notes",
            json={
                "student_id": "stu_n1",
                "lesson_id": 1,
                "title": "Force Notes",
                "body": "బలం = పుష్ లేదా పుల్",
                "language": "bilingual",
                "sync_event_id": "note_evt_1",
            },
        )
        self.assertEqual(c1.status_code, 201)
        n1_id = c1.get_json()["note"]["id"]

        # Idempotent retry with same sync_event_id
        c1_dup = self.client.post(
            "/api/notes",
            json={
                "student_id": "stu_n1",
                "lesson_id": 1,
                "title": "Force Notes",
                "body": "బలం = పుష్ లేదా పుల్",
                "language": "bilingual",
                "sync_event_id": "note_evt_1",
            },
        )
        self.assertEqual(c1_dup.status_code, 200)
        self.assertTrue(c1_dup.get_json()["duplicate_submission"])

        # Cross-student replay of sync_event_id -> 409
        c1_cross = self.client.post(
            "/api/notes",
            json={
                "student_id": "stu_n2",
                "title": "Steal",
                "body": "Body",
                "sync_event_id": "note_evt_1",
            },
        )
        self.assertEqual(c1_cross.status_code, 409)

        # Create second note
        self.client.post(
            "/api/notes",
            json={
                "student_id": "stu_n1",
                "title": "General Note",
                "body": "Remember formulas",
                "language": "en",
            },
        )

        # List with filter & pagination
        list_res = self.client.get("/api/notes?student_id=stu_n1&language=bilingual&page=1&limit=5")
        self.assertEqual(list_res.status_code, 200)
        lb = list_res.get_json()
        self.assertEqual(len(lb["notes"]), 1)
        self.assertEqual(lb["notes"][0]["lesson_title"], "Force and Pressure")
        self.assertEqual(lb["pagination"]["total_notes"], 1)

        # Update forbidden for another student (403)
        upd_forbid = self.client.put(
            f"/api/notes/{n1_id}",
            json={"student_id": "stu_n2", "title": "Hacked"},
        )
        self.assertEqual(upd_forbid.status_code, 403)

        # Valid update
        upd_ok = self.client.patch(
            f"/api/notes/{n1_id}",
            json={"student_id": "stu_n1", "title": "Updated Force Notes"},
        )
        self.assertEqual(upd_ok.status_code, 200)
        self.assertEqual(upd_ok.get_json()["note"]["title"], "Updated Force Notes")

        # Delete forbidden for another student (403), then valid delete (200)
        del_forbid = self.client.delete(f"/api/notes/{n1_id}?student_id=stu_n2")
        self.assertEqual(del_forbid.status_code, 403)

        del_ok = self.client.delete(f"/api/notes/{n1_id}?student_id=stu_n1")
        self.assertEqual(del_ok.status_code, 200)

        del_missing = self.client.delete(f"/api/notes/{n1_id}?student_id=stu_n1")
        self.assertEqual(del_missing.status_code, 404)

    def test_notes_validation_errors(self):
        missing_lesson = self.client.post(
            "/api/notes",
            json={"student_id": "stu_n1", "lesson_id": 999, "title": "T", "body": "B"},
        )
        self.assertEqual(missing_lesson.status_code, 404)

        bad_lang = self.client.post(
            "/api/notes",
            json={"student_id": "stu_n1", "title": "T", "body": "B", "language": "es"},
        )
        self.assertEqual(bad_lang.status_code, 400)

    def test_lesson_keyword_search_and_wildcard_escaping(self):
        # English title search
        r1 = self.client.get("/api/lessons?q=pressure")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(len(r1.get_json()["lessons"]), 1)
        self.assertEqual(r1.get_json()["lessons"][0]["lesson_code"], "SCI-8-01")

        # Telugu title search
        r2 = self.client.get("/api/lessons?q=పీడనం")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(len(r2.get_json()["lessons"]), 1)

        # Literal '%' wildcard escaping matches only '100% Algebra'
        r3 = self.client.get("/api/lessons?q=100%25")
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(len(r3.get_json()["lessons"]), 1)
        self.assertEqual(r3.get_json()["lessons"][0]["lesson_code"], "MATH-8-01")

        # Empty q rejected
        r4 = self.client.get("/api/lessons?q=")
        self.assertEqual(r4.status_code, 400)


if __name__ == "__main__":
    unittest.main()
