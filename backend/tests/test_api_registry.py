import os
import tempfile
import unittest

from app import create_app
from config import Config
from services.api_contract_service import (
    clear_openapi_cache,
    extract_flask_routes,
    load_openapi_spec,
)


class TestAPIRegistry(unittest.TestCase):
    def setUp(self):
        clear_openapi_cache()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "registry.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)

    def tearDown(self):
        clear_openapi_cache()
        self.tmpdir.cleanup()

    def test_all_expected_blueprints_and_openapi_cache_work(self):
        routes = extract_flask_routes(self.app)
        expected_paths = {
            "/api/health",
            "/api/health/ready",
            "/api/auth/enroll",
            "/api/auth/login",
            "/api/auth/refresh",
            "/api/auth/logout",
            "/api/auth/me",
            "/api/lessons",
            "/api/lessons/{lesson_id}",
            "/api/progress",
            "/api/progress/{student_id}",
            "/api/quiz/generate",
            "/api/quiz/submit",
            "/api/quiz/attempts",
            "/api/recommendations",
            "/api/insights",
            "/api/insights/student/{student_id}",
            "/api/insights/student/{student_id}/trends",
            "/api/insights/student/{student_id}/risk",
            "/api/insights/student/{student_id}/topics",
            "/api/insights/student/{student_id}/report",
            "/api/insights/student/{student_id}/goals",
            "/api/insights/goals/{goal_id}",
            "/api/insights/goals/{goal_id}/progress",
            "/api/insights/overview",
            "/api/insights/overview/report",
            "/api/notes",
            "/api/notes/{note_id}",
            "/api/sync",
            "/api/sync/batches",
            "/api/sync/batches/{batch_id}",
            "/api/sync/conflicts",
            "/api/sync/conflicts/{event_id}/resolve",
            "/api/sync/diagnostics",
            "/api/sync/events/{event_id}",
            "/api/sync/retryable",
            "/api/sync/lessons/manifest",
            "/api/sync/lessons/changes",
            "/api/assistant",
            "/api/assistant/context/{student_id}",
            "/api/students/me/export",
            "/api/students/me/import/preview",
            "/api/students/me/import",
            "/api/study-plans",
            "/api/study-plans/{plan_id}",
            "/api/study-plans/{plan_id}/sessions",
            "/api/study-sessions/{session_id}",
            "/api/study-sessions/{session_id}/start",
            "/api/study-sessions/{session_id}/pause",
            "/api/study-sessions/{session_id}/resume",
            "/api/study-sessions/{session_id}/complete",
            "/api/students/{student_id}/study-plans",
            "/api/students/{student_id}/study-goals",
            "/api/students/{student_id}/study-planner/upcoming",
            "/api/students/{student_id}/study-planner/overview",
            "/api/v1/students/{student_id}/evidence",
            "/api/v1/students/{student_id}/evidence/summary",
            "/api/v1/students/{student_id}/evidence/history",
            "/api/v1/students/{student_id}/evidence/topics",
            "/api/v1/students/{student_id}/evidence/types",
            "/api/v1/students/{student_id}/timeline",
            "/api/v1/students/{student_id}/learning-summary",
            "/api/v1/students/{student_id}/activity-report",
            "/api/v1/students/{student_id}/topic-history",
            "/api/v1/students/{student_id}/progress-comparison",
            "/api/v1/students/{student_id}/assessment-report",
            "/api/v1/students/{student_id}/evidence/quality",
            "/api/v1/students/evidence/diagnostics",
            "/api/v1/students/{student_id}/revision-schedule",
            "/api/v1/students/{student_id}/revision-sessions",
            "/api/v1/students/{student_id}/revision-sessions/{revision_id}",
            "/api/v1/students/{student_id}/study-plans/generate",
            "/api/v1/students/{student_id}/study-planning/analytics",
            "/api/v1/question-bank",
            "/api/v1/question-bank/{question_id}",
            "/api/v1/assessments",
            "/api/v1/assessments/{assessment_id}",
            "/api/v1/assessments/{assessment_id}/attempts",
            "/api/v1/assessments/attempts/{attempt_id}/answers",
            "/api/v1/assessments/attempts/{attempt_id}/submit",
            "/api/v1/assessments/attempts/{attempt_id}/result",
            "/api/v1/assessments/attempts/{attempt_id}/evaluate",
            "/api/v1/assessments/attempts/{attempt_id}/publish",
            "/api/v1/assessments/attempts/{attempt_id}/reviews",
            "/api/v1/assessments/reviews/{review_id}",
            "/api/v1/assessments/{assessment_id}/analytics",
            "/api/v1/students/{student_id}/notifications",
            "/api/v1/students/{student_id}/notifications/sync",
            "/api/v1/students/{student_id}/notifications/{notification_id}/read",
            "/api/v1/students/{student_id}/notifications/read-all",
            "/api/v1/students/{student_id}/notification-preferences",
            "/api/v1/jobs",
            "/api/v1/jobs/{job_id}",
            "/api/v1/jobs/{job_id}/execute",
            "/api/v1/jobs/{job_id}/retry",
            "/api/v1/jobs/recover",
            "/api/v1/admin/monitoring",
            "/api/v1/multimodal/packages",
            "/api/v1/multimodal/packages/{package_id}",
            "/api/v1/multimodal/packages/{package_code}/versions",
            "/api/v1/multimodal/packages/{package_id}/assets",
            "/api/v1/multimodal/packages/{package_id}/manifest",
            "/api/v1/multimodal/sync/updates",
            "/api/v1/students/{student_id}/multimodal-activities",
            "/api/v1/multimodal/packages/{package_code}/compare",
            "/api/v1/multimodal/packages/{package_id}/manifest/verify",
            "/api/v1/multimodal/health",
            "/api/v1/multimodal/packages/{package_id}/validate",
            "/api/v1/multimodal/packages/incomplete",
            "/api/v1/integrations/events",
            "/api/v1/integrations/health",
            "/api/v1/integrations/events/{event_row_id}/resolve",
            "/api/v1/governance/retention-policy",
            "/api/v1/governance/students/{student_id}/preview",
            "/api/v1/governance/audit-log",
            "/api/v1/students/{student_id}/learning-goals",
            "/api/v1/learning-goals/{goal_id}",
            "/api/v1/students/{student_id}/journeys",
            "/api/v1/journeys/{journey_id}",
            "/api/v1/journeys/{journey_id}/pause",
            "/api/v1/journeys/{journey_id}/resume",
            "/api/v1/journeys/{journey_id}/complete",
            "/api/v1/journeys/{journey_id}/cancel",
            "/api/v1/journeys/{journey_id}/history",
            "/api/v1/journeys/{journey_id}/activities",
            "/api/v1/journey-activities/{activity_id}/start",
            "/api/v1/journey-activities/{activity_id}/complete",
            "/api/v1/journey-activities/{activity_id}/skip",
            "/api/v1/students/{student_id}/ai-decisions",
            "/api/v1/students/{student_id}/interventions",
            "/api/v1/interventions/{intervention_id}",
            "/api/v1/students/{student_id}/learner-state",
            "/api/v1/unified-evidence/sources",
            "/api/v1/students/{student_id}/unified-evidence",
            "/api/v1/students/{student_id}/competencies/evidence",
            "/api/v1/students/{student_id}/skill-passport",
            "/api/v1/students/{student_id}/curriculum-evidence",
            "/api/v1/students/{student_id}/learning-patterns/evidence",
            "/api/v1/learning-groups",
            "/api/v1/learning-groups/{group_id}",
            "/api/v1/learning-groups/{group_id}/members",
            "/api/v1/learning-groups/{group_id}/members/{target_student_id}",
            "/api/v1/learning-groups/{group_id}/members/{target_student_id}/role",
            "/api/v1/learning-groups/{group_id}/history",
            "/api/v1/peer-teaching/sessions",
            "/api/v1/peer-teaching/sessions/{session_id}",
            "/api/v1/socratic-discussions",
            "/api/v1/socratic-discussions/{discussion_id}/messages",
            "/api/v1/socratic-discussions/messages/{message_id}/moderation",
            "/api/v1/socratic-discussions/{discussion_id}/close",
            "/api/v1/students/{student_id}/evidence/verify-references",
            "/api/v1/students/{student_id}/evidence/integrity-report",
            "/api/v1/competencies/evidence/{evidence_id}/verify",
            "/api/v1/learning-groups/{group_id}/status",
            "/api/v1/learning-groups/{group_id}/activity-summary",
            "/api/v1/socratic-discussions/{discussion_id}/participants",
        }
        self.assertEqual(set(routes.keys()), expected_paths)

        spec_1 = load_openapi_spec(use_cache=True)
        spec_2 = load_openapi_spec(use_cache=True)
        self.assertIs(spec_1, spec_2)


if __name__ == "__main__":
    unittest.main()
