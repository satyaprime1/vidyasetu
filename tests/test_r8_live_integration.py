"""Round 8 Maximum-Strength Live + Loopback HTTP Integration Unit Tests (stdlib unittest only)."""

import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import verify_r8_live_integration as r8  # noqa: E402


class TestR8LiveIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        cls.quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]

    def test_loopback_suite_full_journey_and_headers_pass(self):
        metrics = r8.run_integration_suite(mode="loopback", write_outputs=False)
        self.assertEqual(metrics["mode"], "loopback")
        self.assertEqual(metrics["overallStatus"], "PASS")
        self.assertEqual(metrics["failedChecks"], 0)
        self.assertTrue(metrics["tenantIsolation"]["status"] == "PASS")
        self.assertTrue(metrics["tamperedReplay"]["status"] == "PASS")
        self.assertTrue(metrics["etagGzipCheck"]["status"] == "PASS")
        self.assertTrue(metrics["restartDurability"]["status"] == "PASS")
        self.assertTrue(metrics["retryRecovery"]["status"] == "PASS")
        self.assertTrue(metrics["timeoutCheck"]["status"] == "PASS")
        self.assertEqual(len(metrics["contractFingerprintSha256"]), 64)

    def test_cross_student_tenant_isolation_zero_leakage(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            cfg = {
                "studentA": "student_qa_a",
                "studentB": "student_qa_b",
                "event_id": "unit-tenant-a",
                "lesson_id": "EVS-G8-EN-001",
                "note": "తెలుగు నోట్ కేవలం Student A మాత్రమే చూడాలి.",
                "timestamp_utc": "2026-12-27T07:15:00Z",
            }
            res = r8._run_tenant_isolation(base_url, cfg, "http://localhost:5173", timeout=3.0)
            self.assertEqual(res["status"], "PASS")
            self.assertFalse(res["leaked"])
            self.assertEqual(res["studentBCount"], 0)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_tampered_replay_rejected_with_409_while_identical_dedups(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            cfg = {
                "event_id": "unit-tamper-001",
                "lesson_id": "MATH-G8-TE-001",
                "original_score": 2,
                "tampered_score": 3,
                "max_score": 3,
                "original_note": "అసలు మార్కులు 2/3.",
                "tampered_note": "మార్చిన మార్కులు 3/3.",
                "timestamp_utc": "2026-12-27T07:16:00Z",
            }
            res = r8._run_tampered_replay(base_url, cfg, "http://localhost:5173", timeout=3.0)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["identicalReplayStatus"], 200)
            self.assertIn(res["tamperedStatus"], (400, 409))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_etag_conditional_get_304_and_gzip_negotiation(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            res = r8._run_etag_gzip_check(base_url, {"path": "/api/lessons"}, "http://localhost:5173", timeout=3.0)
            self.assertEqual(res["status"], "PASS")
            self.assertTrue(res["gzipEncoded"])
            self.assertEqual(res["conditionalStatus"], 304)
            self.assertGreater(res["savedBytes"], 0)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_restart_durability_preserves_telugu_note_and_quiz_score(self):
        cfg = {
            "event_id": "unit-restart-001",
            "lesson_id": "SCI-G8-TE-002",
            "status": "completed",
            "score": 3,
            "max_score": 3,
            "note": "రీస్టార్ట్ తర్వాత కూడా తెలుగు నోట్ సురక్షితం.",
            "timestamp_utc": "2026-12-27T07:12:00Z",
        }
        res = r8._run_restart_durability(self.lessons, self.quizzes, cfg, "http://localhost:5173", timeout=3.0)
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["completedSurvived"])
        self.assertTrue(res["quizAccuracySurvived"])
        self.assertTrue(res["teluguNoteSurvived"])

    def test_get_lessons_preserves_telugu_unicode_over_http(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            status, headers, raw, _, err = r8._http_request(f"{base_url}/api/lessons", "GET")
            self.assertIsNone(err)
            self.assertEqual(status, 200)
            self.assertIn("utf-8", r8._header_get_ci(headers, "Content-Type").lower())
            self.assertEqual(r8._header_get_ci(headers, "X-Content-Type-Options").lower(), "nosniff")
            payload = json.loads(raw.decode("utf-8"))
            self.assertTrue(r8._has_telugu_unicode(payload))
            self.assertEqual(payload["count"], 10)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_16_thread_concurrent_duplicate_sync_burst_mutates_once(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            burst_cfg = {
                "workers": 16,
                "event_id": "unit-burst-16",
                "lesson_id": "EVS-G8-TE-001",
                "status": "completed",
                "note": "నీటి సంరక్షణ (16-thread burst).",
                "timestamp_utc": "2026-12-27T07:05:00Z",
                "expected_accepted": 1,
                "expected_deduplicated": 15,
            }
            res = r8._run_concurrent_burst(base_url, burst_cfg, "http://localhost:5173", timeout=3.0)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["accepted"], 1)
            self.assertEqual(res["deduplicated"], 15)
            self.assertEqual(res["serverErrors"], 0)
            self.assertEqual(res["networkErrors"], 0)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_429_retry_after_503_recovery_and_slow_timeout_safety(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            retry_cfg = {
                "endpoint": "/api/sync",
                "maxRetries": 4,
                "backoffCapSeconds": 1.0,
                "event_id": "unit-retry-001",
                "lesson_id": "SCI-G8-TE-001",
                "status": "completed",
                "note": "పునఃప్రయత్నం తర్వాత సేవ్ అయింది.",
                "timestamp_utc": "2026-12-27T07:10:00Z",
            }
            res = r8._run_retry_recovery(base_url, retry_cfg, "http://localhost:5173", timeout=3.0)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["statuses"], [429, 503, 200])
            t_res = r8._run_timeout_check(base_url, {"path": "/api/insights", "clientTimeoutSec": 0.15}, "http://localhost:5173")
            self.assertEqual(t_res["status"], "PASS")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_malformed_json_missing_fields_oversized_and_405_return_4xx(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes, note_max_chars=10000)
        try:
            st_bad, headers_bad, raw_bad, _, err_bad = r8._http_request(f"{base_url}/api/sync", "POST", body_bytes=b"{broken json")
            self.assertIsNone(err_bad)
            self.assertEqual(st_bad, 400)
            self.assertIn("application/json", r8._header_get_ci(headers_bad, "Content-Type").lower())
            self.assertIn("error", json.loads(raw_bad.decode("utf-8")))

            st_miss, _, raw_miss, _, _ = r8._http_request(f"{base_url}/api/progress", "POST", body_bytes=json.dumps({"status": "completed"}).encode("utf-8"))
            self.assertEqual(st_miss, 400)
            self.assertIn("error", json.loads(raw_miss.decode("utf-8")))

            oversized = json.dumps({"event_id": "unit-big-001", "lesson_id": "SCI-G8-EN-001", "status": "in_progress", "note": "A" * 12000, "timestamp_utc": "2026-12-27T07:11:00Z"}).encode("utf-8")
            st_big, _, raw_big, _, _ = r8._http_request(f"{base_url}/api/progress", "POST", body_bytes=oversized)
            self.assertIn(st_big, (400, 413))
            self.assertIn("error", json.loads(raw_big.decode("utf-8")))

            st_405, _, raw_405, _, _ = r8._http_request(f"{base_url}/api/lessons", "DELETE")
            self.assertEqual(st_405, 405)
            self.assertIn("error", json.loads(raw_405.decode("utf-8")))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_xss_script_payload_returned_safely_as_json(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            xss_note = "మానవ పోషణ <script>alert('xss')</script>"
            body = json.dumps({"event_id": "unit-xss-001", "lesson_id": "SCI-G8-TE-003", "status": "in_progress", "note": xss_note, "timestamp_utc": "2026-12-27T07:06:00Z"}, ensure_ascii=False).encode("utf-8")
            status, headers, raw, _, err = r8._http_request(f"{base_url}/api/progress", "POST", body_bytes=body)
            self.assertIsNone(err)
            self.assertIn(status, (200, 201))
            self.assertIn("application/json", r8._header_get_ci(headers, "Content-Type").lower())
            self.assertEqual(json.loads(raw.decode("utf-8"))["note"], xss_note)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_stateful_journey_updates_insights_accurately(self):
        server, thread, base_url = r8._create_reference_server(self.lessons, self.quizzes)
        try:
            body = json.dumps({"event_id": "unit-journey-001", "lesson_id": "MATH-G8-EN-001", "status": "completed", "score": 2, "max_score": 4, "timestamp_utc": "2026-12-27T07:07:00Z"}).encode("utf-8")
            st, _, _, _, err = r8._http_request(f"{base_url}/api/progress", "POST", body_bytes=body)
            self.assertIsNone(err)
            self.assertEqual(st, 201)
            st_i, _, raw_i, _, err_i = r8._http_request(f"{base_url}/api/insights", "GET")
            self.assertIsNone(err_i)
            self.assertEqual(st_i, 200)
            ins = json.loads(raw_i.decode("utf-8"))
            self.assertEqual(ins["completed_count"], 1)
            self.assertEqual(ins["completion_percent"], 10.0)
            self.assertEqual(ins["quiz_accuracy_percent"], 50.0)
            self.assertEqual(len(ins["weak_topics"]), 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_schema_drift_and_compare_to_loopback_detect_changes(self):
        issues = r8.detect_schema_drift(payload={"count": True, "extra": 1}, required_keys=["count", "lessons"], expected_types={"count": "int", "lessons": "list"})
        self.assertTrue(any("Missing required key 'lessons'" in msg for msg in issues))
        self.assertTrue(any("Field 'count' expected int, got bool" in msg for msg in issues))
        fp1 = r8.compute_contract_fingerprint([{"id": "A", "keys": ["count", "lessons"]}])
        fp2 = r8.compute_contract_fingerprint([{"id": "A", "keys": ["count"]}])
        self.assertNotEqual(fp1, fp2)
        diff = r8.compare_to_loopback(
            {"contractFingerprintSha256": fp1, "results": [{"id": "R8-HTTP-01", "actualStatusCode": 500, "p95Ms": 10}]},
            {"contractFingerprintSha256": fp2, "results": [{"id": "R8-HTTP-01", "actualStatusCode": 200, "p95Ms": 5, "p95BudgetMs": 500}]},
        )
        self.assertEqual(diff["status"], "DRIFT")
        self.assertGreaterEqual(diff["diffCount"], 2)

    def test_unreachable_live_base_url_fails_gracefully_with_bug_draft(self):
        metrics = r8.run_integration_suite(mode="live", base_url="http://127.0.0.1:1", timeout=0.4, write_outputs=False)
        self.assertEqual(metrics["mode"], "live")
        self.assertEqual(metrics["overallStatus"], "FAIL")
        self.assertGreater(metrics["failedChecks"], 0)
        self.assertGreater(len(metrics["bugDrafts"]), 0)
        self.assertIn("Bug Draft:", metrics["bugDrafts"][0])


if __name__ == "__main__":
    unittest.main()
