"""Comprehensive tests for Round 7 Question Bank, Assessment, Attempt, Evaluation, Result & Review Engine."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from tests.auth_test_helper import provision_and_login


class TestAssessmentEngine(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "assessment_engine.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "test-internal-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        self.admin_headers = provision_and_login(self.app, student_id="admin-1", role="admin")["headers"]
        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]
        self.stu2_headers = provision_and_login(self.app, student_id="stu-2", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_full_assessment_lifecycle_security_and_review(self):
        # 1. Student cannot create question-bank items (403)
        self.assertEqual(
            self.client.post(
                "/api/v1/question-bank",
                json={"subject": "Math", "topic": "Algebra", "question_type": "mcq", "question_text": "1+1?", "options": ["1", "2"], "correct_answer": "2"},
                headers=self.stu1_headers,
            ).status_code,
            403,
        )

        # 2. Admin creates 1 MCQ (2 marks) and 1 descriptive (5 marks)
        q1_res = self.client.post(
            "/api/v1/question-bank",
            json={
                "subject": "Mathematics",
                "topic": "Linear Equations",
                "question_type": "mcq",
                "difficulty": "easy",
                "question_text": "Solve 2x = 8",
                "options": ["2", "4", "6", "8"],
                "correct_answer": "4",
                "marks": 2,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(q1_res.status_code, 201)
        q1_id = q1_res.get_json()["question"]["id"]

        q2_res = self.client.post(
            "/api/v1/question-bank",
            json={
                "subject": "Mathematics",
                "topic": "Linear Equations",
                "question_type": "descriptive",
                "difficulty": "medium",
                "question_text": "Explain balancing an equation.",
                "marks": 5,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(q2_res.status_code, 201)
        q2_id = q2_res.get_json()["question"]["id"]

        # 3. Blueprint fails fast when requesting more questions than available
        bad_bp = self.client.post(
            "/api/v1/assessments",
            json={
                "title": "Unfulfillable Exam",
                "subject": "Mathematics",
                "blueprint": {"difficulty_distribution": {"hard": 2}},
            },
            headers=self.admin_headers,
        )
        self.assertEqual(bad_bp.status_code, 400)

        # 4. Create assessment via valid blueprint (1 easy + 1 medium)
        a_res = self.client.post(
            "/api/v1/assessments",
            json={
                "title": "Midterm Algebra",
                "subject": "Mathematics",
                "duration_minutes": 45,
                "attempt_limit": 1,
                "blueprint": {"difficulty_distribution": {"easy": 1, "medium": 1}},
            },
            headers=self.admin_headers,
        )
        self.assertEqual(a_res.status_code, 201)
        a_id = a_res.get_json()["assessment"]["id"]
        self.assertEqual(a_res.get_json()["assessment"]["max_marks"], 7)

        # 5. Draft assessment is hidden from students (403)
        self.assertEqual(
            self.client.get(f"/api/v1/assessments/{a_id}", headers=self.stu1_headers).status_code,
            403,
        )

        # 6. Publish assessment, then edit question bank (snapshot protects published paper!)
        pub_res = self.client.patch(
            f"/api/v1/assessments/{a_id}",
            json={"status": "published"},
            headers=self.admin_headers,
        )
        self.assertEqual(pub_res.status_code, 200)

        upd_q = self.client.patch(
            f"/api/v1/question-bank/{q1_id}",
            json={"question_text": "Edited later in bank", "marks": 10},
            headers=self.admin_headers,
        )
        self.assertEqual(upd_q.status_code, 200)
        self.assertEqual(upd_q.get_json()["question"]["version"], 2)

        # Student sees original snapshotted question and NO correct_answer
        stu_view = self.client.get(f"/api/v1/assessments/{a_id}", headers=self.stu1_headers)
        self.assertEqual(stu_view.status_code, 200)
        stu_q1 = [q for q in stu_view.get_json()["assessment"]["questions"] if q["id"] == q1_id][0]
        self.assertEqual(stu_q1["question_text"], "Solve 2x = 8")
        self.assertNotIn("correct_answer", stu_q1)

        # 7. Student starts attempt (idempotent on sync_event_id)
        att_res = self.client.post(
            f"/api/v1/assessments/{a_id}/attempts",
            json={"sync_event_id": "att-sync-1"},
            headers=self.stu1_headers,
        )
        self.assertEqual(att_res.status_code, 201)
        att_id = att_res.get_json()["attempt"]["id"]

        att_replay = self.client.post(
            f"/api/v1/assessments/{a_id}/attempts",
            json={"sync_event_id": "att-sync-1"},
            headers=self.stu1_headers,
        )
        self.assertEqual(att_replay.status_code, 200)
        self.assertEqual(att_replay.get_json()["attempt"]["id"], att_id)

        # 8. Student saves answers (other student gets 403)
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/attempts/{att_id}/answers",
                json={"answers": [{"question_id": q1_id, "answer_text": "4"}]},
                headers=self.stu2_headers,
            ).status_code,
            403,
        )
        save_res = self.client.post(
            f"/api/v1/assessments/attempts/{att_id}/answers",
            json={
                "answers": [
                    {"question_id": q1_id, "answer_text": "4"},
                    {"question_id": q2_id, "answer_text": "Add or subtract same value on both sides."},
                ],
                "sync_event_id": "ans-sync-1",
            },
            headers=self.stu1_headers,
        )
        self.assertEqual(save_res.status_code, 200)

        # 9. Submit attempt -> objective graded (2/2), subjective pending -> partially_evaluated
        sub_res = self.client.post(
            f"/api/v1/assessments/attempts/{att_id}/submit",
            headers=self.stu1_headers,
        )
        self.assertEqual(sub_res.status_code, 200)
        self.assertEqual(sub_res.get_json()["attempt"]["status"], "partially_evaluated")
        self.assertEqual(sub_res.get_json()["attempt"]["awarded_marks"], 2.0)

        # Cannot modify answers after submit (409)
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/attempts/{att_id}/answers",
                json={"answers": [{"question_id": q1_id, "answer_text": "2"}]},
                headers=self.stu1_headers,
            ).status_code,
            409,
        )

        # Cannot publish while partially_evaluated (409) and student cannot view unpublished result (403)
        self.assertEqual(
            self.client.post(f"/api/v1/assessments/attempts/{att_id}/publish", headers=self.admin_headers).status_code,
            409,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/assessments/attempts/{att_id}/result", headers=self.stu1_headers).status_code,
            403,
        )

        # 10. AI/Internal service submits descriptive evaluation -> evaluated -> publish -> student views result
        eval_res = self.client.post(
            f"/api/v1/assessments/attempts/{att_id}/evaluate",
            json={
                "evaluations": [
                    {
                        "question_id": q2_id,
                        "awarded_marks": 4.0,
                        "evaluation_status": "manually_evaluated",
                        "feedback": "Clear explanation.",
                    }
                ]
            },
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(eval_res.status_code, 200)
        self.assertEqual(eval_res.get_json()["evaluation"]["status"], "evaluated")
        self.assertEqual(eval_res.get_json()["evaluation"]["awarded_marks"], 6.0)

        self.assertEqual(
            self.client.post(f"/api/v1/assessments/attempts/{att_id}/publish", headers=self.admin_headers).status_code,
            200,
        )
        res_stu = self.client.get(
            f"/api/v1/assessments/attempts/{att_id}/result", headers=self.stu1_headers
        )
        self.assertEqual(res_stu.status_code, 200)
        self.assertEqual(res_stu.get_json()["result"]["awarded_marks"], 6.0)

        # 11. Student requests review -> Admin approves mark change -> total updates to 7.0
        rev_req = self.client.post(
            f"/api/v1/assessments/attempts/{att_id}/reviews",
            json={"question_id": q2_id, "reason": "Included complete step-by-step example"},
            headers=self.stu1_headers,
        )
        self.assertEqual(rev_req.status_code, 201)
        rev_id = rev_req.get_json()["review"]["id"]

        rev_resolve = self.client.patch(
            f"/api/v1/assessments/reviews/{rev_id}",
            json={"status": "approved", "revised_marks": 5.0, "decision_notes": "Full credit"},
            headers=self.admin_headers,
        )
        self.assertEqual(rev_resolve.status_code, 200)
        self.assertEqual(rev_resolve.get_json()["review"]["previous_marks"], 4.0)
        self.assertEqual(rev_resolve.get_json()["review"]["revised_marks"], 5.0)

        # 12. Admin checks assessment analytics
        an_res = self.client.get(
            f"/api/v1/assessments/{a_id}/analytics", headers=self.admin_headers
        )
        self.assertEqual(an_res.status_code, 200)
        self.assertEqual(an_res.get_json()["analytics"]["average_marks"], 7.0)


if __name__ == "__main__":
    unittest.main()
