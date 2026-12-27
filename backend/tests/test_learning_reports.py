import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import db_transaction
from services.learning_insights_service import invalidate_insights_cache
from services.learning_reports_service import sanitize_csv_cell
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import provision_and_login


class TestLearningReports(unittest.TestCase):
    def setUp(self):
        reset_rate_limiter()
        invalidate_insights_cache()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "reports.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()
        self.stu = provision_and_login(self.app, student_id="stu-rep-1", role="student")
        self.admin = provision_and_login(self.app, student_id="adm-rep-1", role="admin")

        with db_transaction(self.db_path) as conn:
            conn.execute(
                "INSERT INTO lessons (id, lesson_code, subject, grade, title, content_en) "
                "VALUES (1, 'SCI-1', 'Science', 'Class 8', 'Light', 'Optics')"
            )

    def tearDown(self):
        invalidate_insights_cache()
        reset_rate_limiter()
        self.tmpdir.cleanup()

    def test_csv_formula_neutralization_and_student_and_cohort_reports(self):
        self.assertEqual(sanitize_csv_cell("=CMD()"), "'=CMD()")
        self.assertEqual(sanitize_csv_cell("+1+1"), "'+1+1")
        self.assertEqual(sanitize_csv_cell("Science"), "Science")

        json_rep = self.client.get(
            "/api/insights/student/stu-rep-1/report?format=json",
            headers=self.stu["headers"],
        )
        self.assertEqual(json_rep.status_code, 200)
        self.assertIn("topics", json_rep.get_json()["report"])

        csv_rep = self.client.get(
            "/api/insights/student/stu-rep-1/report?format=csv",
            headers=self.stu["headers"],
        )
        self.assertEqual(csv_rep.status_code, 200)
        self.assertEqual(csv_rep.mimetype, "text/csv")
        self.assertIn("subject,total_lessons", csv_rep.get_data(as_text=True))

        self.assertEqual(
            self.client.get(
                "/api/insights/overview/report?format=csv", headers=self.stu["headers"]
            ).status_code,
            403,
        )
        cohort_csv = self.client.get(
            "/api/insights/overview/report?format=csv", headers=self.admin["headers"]
        )
        self.assertEqual(cohort_csv.status_code, 200)
        self.assertIn("stu-rep-1", cohort_csv.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
