"""Round 3 tests for AI Assistant Integration (timeouts/malformed) and Sync Conflicts."""

import os
import tempfile
import time
import unittest
from app import create_app
from database import get_db_connection
from services.ai_provider import (
    AssistantProvider,
    clear_assistant_provider,
    register_assistant_provider,
)
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class _SlowProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "slow_provider"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        time.sleep(0.3)
        return {"answer": "Late", "language": language, "source": self.provider_name}


class _MalformedProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "bad_provider"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        return {"not_answer": 123}


class _SubjectAwareProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "gemini_adapter"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        return {
            "answer": f"[{subject_context}] ({language}) {question}",
            "language": language,
            "source": self.provider_name,
        }


class TestRound3AIAndSync(unittest.TestCase):
    """Verify AI timeout/malformed handling and Sync conflict detection."""

    def setUp(self):
        clear_assistant_provider()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_r3_ai_sync.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "AI_PROVIDER_TIMEOUT_SECONDS": 0.05,
            }
        )
        self.client = make_authenticated_client(self.app)
        conn = get_db_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                    "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Force content');"
                )
        finally:
            conn.close()

    def tearDown(self):
        clear_assistant_provider()
        self.temp_dir.cleanup()

    def test_assistant_subject_context_timeout_and_malformed_response(self):
        register_assistant_provider(_SubjectAwareProvider())
        ok_res = self.client.post(
            "/api/assistant",
            json={
                "question": "Explain gravity",
                "preferred_language": "te",
                "lesson_id": 1,
            },
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertIn("[Science]", ok_res.get_json()["answer"])

        register_assistant_provider(_SlowProvider())
        timeout_res = self.client.post(
            "/api/assistant", json={"question": "Explain gravity", "language": "en"}
        )
        self.assertEqual(timeout_res.status_code, 504)
        self.assertEqual(timeout_res.get_json()["error"]["code"], "AI_PROVIDER_TIMEOUT")

        register_assistant_provider(_MalformedProvider())
        bad_res = self.client.post(
            "/api/assistant", json={"question": "Explain gravity", "language": "en"}
        )
        self.assertEqual(bad_res.status_code, 502)
        self.assertEqual(
            bad_res.get_json()["error"]["code"], "AI_PROVIDER_INVALID_RESPONSE"
        )

    def test_sync_conflicting_payload_and_stale_timestamp_preserve_server_state(self):
        # 1. Newer progress recorded on server at 12:00Z
        self.client.post(
            "/api/progress",
            json={
                "student_id": "stu_conf",
                "lesson_id": 1,
                "status": "completed",
                "completion_percent": 100,
                "activity_timestamp": "2026-12-27T12:00:00Z",
                "sync_event_id": "evt_orig",
            },
        )

        # 2. Stale offline event (10:00Z) tries to overwrite completed -> in_progress
        stale_res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_conf",
                "events": [
                    {
                        "event_id": "evt_stale_1",
                        "event_type": "lesson_progress",
                        "entity_type": "learning_progress",
                        "entity_id": "1",
                        "payload": {"lesson_id": 1, "status": "in_progress", "completion_percent": 20},
                        "client_timestamp": "2026-12-27T10:00:00Z",
                    }
                ],
            },
        )
        self.assertEqual(stale_res.status_code, 200)
        sb = stale_res.get_json()
        self.assertEqual(sb["status"], "conflict")
        self.assertEqual(len(sb["conflicts"]), 1)
        self.assertEqual(sb["conflicts"][0]["resolution"], "preserved_server_state")

        # Confirm server progress stayed 'completed'
        prog = self.client.get("/api/progress/stu_conf").get_json()
        self.assertEqual(len(prog["completed_lessons"]), 1)

        # 3. Sync new event, then re-send same event_id with DIFFERENT payload -> conflict
        self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_conf",
                "events": [
                    {
                        "event_id": "evt_unique_1",
                        "event_type": "activity",
                        "entity_type": "activity",
                        "entity_id": "1",
                        "payload": {"step": 1},
                        "client_timestamp": "2026-12-27T12:05:00Z",
                    }
                ],
            },
        )
        conf_res = self.client.post(
            "/api/sync",
            json={
                "student_id": "stu_conf",
                "events": [
                    {
                        "event_id": "evt_unique_1",
                        "event_type": "activity",
                        "entity_type": "activity",
                        "entity_id": "1",
                        "payload": {"step": 999},
                        "client_timestamp": "2026-12-27T12:06:00Z",
                    }
                ],
            },
        )
        self.assertEqual(conf_res.status_code, 200)
        self.assertEqual(conf_res.get_json()["conflicts"][0]["event_id"], "evt_unique_1")


if __name__ == "__main__":
    unittest.main()
