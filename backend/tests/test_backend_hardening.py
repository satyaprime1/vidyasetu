"""Tests for VidyaSetu 3.1 production hardening, security, and observability."""

import json
import os
import sqlite3
import tempfile
import threading
import time
import unittest
from app import create_app
from database import db_session, db_transaction, get_db_connection
from services.ai_provider import (
    AssistantProvider,
    clear_assistant_provider,
    register_assistant_provider,
)
from services.rate_limiter import reset_rate_limiter
from tests.auth_test_helper import AuthenticatedTestClient, make_authenticated_client


class _FlakyThenSuccessProvider(AssistantProvider):
    def __init__(self):
        self.calls = 0

    @property
    def provider_name(self):
        return "flaky_provider"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        self.calls += 1
        if self.calls == 1:
            raise ConnectionError("Transient network blip")
        return {"answer": "Recovered answer", "language": language, "source": self.provider_name}


class _AlwaysFailProvider(AssistantProvider):
    @property
    def provider_name(self):
        return "failing_provider"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        raise ConnectionError("Downstream down")


class _SlowBlockingProvider(AssistantProvider):
    def __init__(self, gate):
        self.gate = gate

    @property
    def provider_name(self):
        return "blocking_provider"

    def generate_answer(self, question, language, lesson_context=None, subject_context=None):
        self.gate.wait(timeout=2.0)
        return {"answer": "Done", "language": language, "source": self.provider_name}


class TestBackendHardening(unittest.TestCase):
    """Verify DB lifecycle, health diagnostics, pagination, quiz security, AI resilience, and observability."""

    def setUp(self):
        clear_assistant_provider()
        reset_rate_limiter()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_hardening.db")
        self.app = create_app(
            config_overrides={
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "RATE_LIMIT_ENABLED": True,
                "AI_RATE_LIMIT_PER_MINUTE": 3,
                "QUIZ_RATE_LIMIT_PER_MINUTE": 3,
                "AI_MAX_RETRIES": 1,
                "AI_CIRCUIT_BREAKER_THRESHOLD": 2,
                "AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS": 10.0,
                "AI_MAX_CONCURRENT_REQUESTS": 1,
                "AI_PROVIDER_TIMEOUT_SECONDS": 1.0,
            }
        )
        self.client = make_authenticated_client(self.app)
        self._seed_data()

    def tearDown(self):
        clear_assistant_provider()
        reset_rate_limiter()
        self.temp_dir.cleanup()

    def _seed_data(self):
        with db_transaction(self.db_path, immediate=True) as conn:
            conn.execute(
                "INSERT INTO lessons (lesson_code, subject, grade, title, content_en) "
                "VALUES ('SCI-1', 'Science', 'Class 8', 'Force', 'Content');"
            )
            conn.execute("INSERT INTO quizzes (lesson_id, title) VALUES (1, 'Q1');")
            conn.execute(
                "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option) "
                "VALUES (1, 'SI unit?', ?, 'Newton');",
                (json.dumps(["Newton", "Joule"]),),
            )
            conn.executemany(
                "INSERT INTO activity_events (event_id, student_id, event_type, entity_type, entity_id, payload_json, client_timestamp, sync_status) "
                "VALUES (?, 'stu_pag', 'activity', 'activity', '1', '{}', ?, 'synced');",
                [(f"pg_evt_{i}", f"2026-12-27T00:{i:02d}:00Z") for i in range(35)],
            )

    def test_db_transaction_rollback_and_foreign_key_enforcement(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with db_transaction(self.db_path, immediate=True) as conn:
                conn.execute(
                    "INSERT INTO learning_progress (student_id, lesson_id, status, sync_event_id) "
                    "VALUES ('s1', 9999, 'completed', 'fk_fail_1');"
                )

        with db_session(self.db_path) as conn:
            fk_on = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
            self.assertEqual(fk_on, 1)
            cnt = conn.execute("SELECT COUNT(*) FROM learning_progress;").fetchone()[0]
            self.assertEqual(cnt, 0)

    def test_health_diagnostics_healthy_and_unhealthy(self):
        ok_res = self.client.get("/api/health?details=true")
        self.assertEqual(ok_res.status_code, 200)
        body = ok_res.get_json()
        self.assertEqual(body["checks"], {"database": "ok", "schema": "ok", "integrity": "ok"})

        os.remove(self.db_path)
        bad_res = self.client.get("/api/health")
        self.assertEqual(bad_res.status_code, 503)
        self.assertNotIn("test_hardening.db", bad_res.get_json()["message"])

    def test_progress_activity_pagination_and_validation(self):
        p1 = self.client.get("/api/progress/stu_pag?activity_page=1&activity_limit=10")
        self.assertEqual(p1.status_code, 200)
        b1 = p1.get_json()
        self.assertEqual(len(b1["recent_activity"]), 10)
        self.assertEqual(b1["activity_pagination"]["total_events"], 35)
        self.assertEqual(b1["activity_pagination"]["total_pages"], 4)
        self.assertTrue(b1["activity_pagination"]["has_next"])

        p4 = self.client.get("/api/progress/stu_pag?activity_page=4&activity_limit=10")
        self.assertEqual(len(p4.get_json()["recent_activity"]), 5)
        self.assertFalse(p4.get_json()["activity_pagination"]["has_next"])

        bad_page = self.client.get("/api/progress/stu_pag?activity_page=0")
        self.assertEqual(bad_page.status_code, 400)

        over_limit = self.client.get("/api/progress/stu_pag?activity_limit=101")
        self.assertEqual(over_limit.status_code, 400)

    def test_quiz_sync_event_id_cross_student_ownership_and_rate_limit(self):
        r1 = self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_A", "quiz_id": 1, "answers": {"1": "Newton"}, "sync_event_id": "shared_quiz_evt"},
        )
        self.assertEqual(r1.status_code, 201)

        # Student B replaying Student A's sync_event_id must be rejected with 409
        r_cross = self.client.post(
            "/api/quiz/submit",
            json={"student_id": "stu_B", "quiz_id": 1, "answers": {"1": "Newton"}, "sync_event_id": "shared_quiz_evt"},
        )
        self.assertEqual(r_cross.status_code, 409)

        # Rate limit check on stu_B (limit=3; 1 used above, 2 more allowed, 4th -> 429)
        self.client.post("/api/quiz/submit", json={"student_id": "stu_B", "quiz_id": 1, "answers": {"1": "Newton"}})
        self.client.post("/api/quiz/submit", json={"student_id": "stu_B", "quiz_id": 1, "answers": {"1": "Newton"}})
        r_429 = self.client.post("/api/quiz/submit", json={"student_id": "stu_B", "quiz_id": 1, "answers": {"1": "Newton"}})
        self.assertEqual(r_429.status_code, 429)
        self.assertIn("Retry-After", r_429.headers)

    def test_ai_retry_and_circuit_breaker_and_rate_limit(self):
        flaky = _FlakyThenSuccessProvider()
        register_assistant_provider(flaky)
        ok_res = self.client.post(
            "/api/assistant", json={"student_id": "stu_ai1", "question": "What is force?", "language": "en"}
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertEqual(flaky.calls, 2)

        # Trigger circuit breaker (threshold=2)
        register_assistant_provider(_AlwaysFailProvider())
        self.client.post("/api/assistant", json={"student_id": "stu_ai2", "question": "Q1", "language": "en"})
        self.client.post("/api/assistant", json={"student_id": "stu_ai2", "question": "Q2", "language": "en"})
        cb_open = self.client.post("/api/assistant", json={"student_id": "stu_ai2", "question": "Q3", "language": "en"})
        self.assertEqual(cb_open.status_code, 503)
        self.assertEqual(cb_open.get_json()["error"]["code"], "AI_CIRCUIT_OPEN")

        # 4th call from stu_ai2 hits rate limit (limit=3)
        r_429 = self.client.post("/api/assistant", json={"student_id": "stu_ai2", "question": "Q4", "language": "en"})
        self.assertEqual(r_429.status_code, 429)

    def test_ai_bounded_concurrency_returns_503_when_busy(self):
        gate = threading.Event()
        register_assistant_provider(_SlowBlockingProvider(gate))
        first_result = {}

        def run_first():
            c = AuthenticatedTestClient(self.app.test_client(), self.client._token)
            res = c.post("/api/assistant", json={"student_id": "stu_c1", "question": "Q1", "language": "en"})
            first_result["status"] = res.status_code

        t = threading.Thread(target=run_first)
        t.start()
        time.sleep(0.05)
        second_res = self.client.post(
            "/api/assistant", json={"student_id": "stu_c2", "question": "Q2", "language": "en"}
        )
        gate.set()
        t.join()

        self.assertEqual(first_result["status"], 200)
        self.assertEqual(second_res.status_code, 503)
        self.assertEqual(second_res.get_json()["error"]["code"], "AI_BUSY")

    def test_request_id_header_and_safe_logging(self):
        res1 = self.client.get("/api/health")
        self.assertIn("X-Request-ID", res1.headers)
        self.assertTrue(len(res1.headers["X-Request-ID"]) >= 8)

        res2 = self.client.get("/api/health", headers={"X-Request-ID": "custom-req-123"})
        self.assertEqual(res2.headers["X-Request-ID"], "custom-req-123")

        # Unsafe header value is replaced cleanly
        res3 = self.client.get("/api/health", headers={"X-Request-ID": "bad header value!;<script>"})
        self.assertNotEqual(res3.headers["X-Request-ID"], "bad header value!;<script>")


if __name__ == "__main__":
    unittest.main()
