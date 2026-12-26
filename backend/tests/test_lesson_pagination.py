"""Tests for paginated lesson catalog and SQLite index optimization."""

import os
import tempfile
import unittest
from app import create_app
from database import get_db_connection


class TestLessonPagination(unittest.TestCase):
    """Verify GET /api/lessons pagination, validation, ordering, and indexes."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_pagination.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "DEFAULT_PAGE_SIZE": 10,
                "MAX_PAGE_SIZE": 50,
            }
        )
        self.client = self.app.test_client()
        self._seed_lessons()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed_lessons(self):
        records = [
            ("MATH-8-01", "Mathematics", "Class 8", "Linear Equations", "Content 1", "తెలుగు 1"),
            ("MATH-8-02", "Mathematics", "Class 8", "Rational Numbers", "Content 2", None),
            ("MATH-8-03", "Mathematics", "Class 8", "Quadrilaterals", "Content 3", "తెలుగు 3"),
            ("SCI-8-01", "Science", "Class 8", "Force and Pressure", "Content 4", "తెలుగు 4"),
            ("SCI-8-02", "Science", "Class 8", "Friction", "Content 5", None),
            ("SCI-7-01", "Science", "Class 7", "Heat", "Content 6", None),
        ]
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.executemany(
                    """
                    INSERT INTO lessons (
                        lesson_code, subject, grade, title, content_en, content_te
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    records,
                )
        finally:
            conn.close()

    def test_first_and_second_page_stable_ordering(self):
        page1 = self.client.get("/api/lessons?page=1&limit=2")
        self.assertEqual(page1.status_code, 200)
        b1 = page1.get_json()
        self.assertEqual(b1["status"], "success")
        self.assertEqual(b1["current_page"], 1)
        self.assertEqual(b1["page_size"], 2)
        self.assertEqual(b1["total_lessons"], 6)
        self.assertEqual(b1["total_pages"], 3)
        self.assertTrue(b1["has_next"])
        self.assertFalse(b1["has_previous"])
        self.assertEqual([x["id"] for x in b1["lessons"]], [1, 2])

        page2 = self.client.get("/api/lessons?page=2&limit=2")
        self.assertEqual(page2.status_code, 200)
        b2 = page2.get_json()
        self.assertEqual(b2["current_page"], 2)
        self.assertTrue(b2["has_next"])
        self.assertTrue(b2["has_previous"])
        self.assertEqual([x["id"] for x in b2["lessons"]], [3, 4])

        page3 = self.client.get("/api/lessons?page=3&limit=2")
        b3 = page3.get_json()
        self.assertFalse(b3["has_next"])
        self.assertTrue(b3["has_previous"])
        self.assertEqual([x["id"] for x in b3["lessons"]], [5, 6])

    def test_empty_results_beyond_last_page_and_no_match(self):
        beyond = self.client.get("/api/lessons?page=99&limit=2")
        self.assertEqual(beyond.status_code, 200)
        b_beyond = beyond.get_json()
        self.assertEqual(b_beyond["lessons"], [])
        self.assertEqual(b_beyond["total_lessons"], 6)
        self.assertEqual(b_beyond["total_pages"], 3)
        self.assertFalse(b_beyond["has_next"])
        self.assertTrue(b_beyond["has_previous"])

        no_match = self.client.get("/api/lessons?subject=History&page=1&limit=5")
        self.assertEqual(no_match.status_code, 200)
        b_empty = no_match.get_json()
        self.assertEqual(b_empty["lessons"], [])
        self.assertEqual(b_empty["total_lessons"], 0)
        self.assertEqual(b_empty["total_pages"], 0)
        self.assertFalse(b_empty["has_next"])
        self.assertFalse(b_empty["has_previous"])

    def test_invalid_page_and_limit_parameters(self):
        for bad_page in ("0", "-1", "abc", ""):
            res = self.client.get(f"/api/lessons?page={bad_page}")
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.get_json()["status"], "error")

        for bad_limit in ("0", "-5", "xyz", ""):
            res = self.client.get(f"/api/lessons?limit={bad_limit}")
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.get_json()["status"], "error")

    def test_maximum_page_size_enforcement(self):
        too_large = self.client.get("/api/lessons?limit=51")
        self.assertEqual(too_large.status_code, 400)
        self.assertIn("maximum page size", too_large.get_json()["message"])

        at_max = self.client.get("/api/lessons?limit=50")
        self.assertEqual(at_max.status_code, 200)
        self.assertEqual(at_max.get_json()["page_size"], 50)

    def test_subject_and_class_filtering_with_pagination(self):
        math_p2 = self.client.get("/api/lessons?subject=Mathematics&page=2&limit=2")
        self.assertEqual(math_p2.status_code, 200)
        b_math = math_p2.get_json()
        self.assertEqual(b_math["total_lessons"], 3)
        self.assertEqual(b_math["total_pages"], 2)
        self.assertEqual(len(b_math["lessons"]), 1)
        self.assertEqual(b_math["lessons"][0]["lesson_code"], "MATH-8-03")

        class8_p1 = self.client.get("/api/lessons?class=Class%208&page=1&limit=3")
        self.assertEqual(class8_p1.status_code, 200)
        b_c8 = class8_p1.get_json()
        self.assertEqual(b_c8["total_lessons"], 5)
        self.assertEqual(b_c8["total_pages"], 2)
        self.assertEqual(len(b_c8["lessons"]), 3)
        self.assertTrue(b_c8["has_next"])

    def test_existing_api_compatibility_without_pagination_params(self):
        res = self.client.get("/api/lessons")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(len(body["lessons"]), 6)
        first = body["lessons"][0]
        for key in (
            "id",
            "lesson_code",
            "title",
            "telugu_title",
            "subject",
            "class",
            "language",
            "content_available",
            "summary",
            "version",
        ):
            self.assertIn(key, first)

    def test_lesson_filter_indexes_exist(self):
        conn = get_db_connection(self.db_path)
        try:
            indexes = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='lessons';"
                ).fetchall()
            }
        finally:
            conn.close()
        self.assertIn("idx_lessons_subject_nocase", indexes)
        self.assertIn("idx_lessons_grade_nocase", indexes)


if __name__ == "__main__":
    unittest.main()
