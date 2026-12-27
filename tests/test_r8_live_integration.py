"""Round 8 Upgraded Live + Loopback HTTP Integration Unit Tests (Python stdlib unittest only)."""

import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import verify_r8_live_integration as r8  # noqa: E402


class TestR8LiveIntegration(unittest.TestCase):
    def test_loopback_suite_full_journey_and_headers_pass(self):
        metrics = r8.run_integration_suite(mode="loopback", write_outputs=False)
        self.assertEqual(metrics["mode"], "loopback")
        self.assertEqual(metrics["overallStatus"], "PASS")
        self.assertEqual(metrics["failedChecks"], 0)
        self.assertEqual(metrics["passedChecks"], metrics["totalChecks"])
        self.assertTrue(metrics["utf8TeluguOk"])
        self.assertTrue(metrics["corsHeadersOk"])
        self.assertTrue(metrics["nosniffHeadersOk"])
        self.assertTrue(metrics["idempotencyOk"])
        self.assertEqual(len(metrics["journeyStrip"]), 6)
        self.assertTrue(all(step["status"] in ("PASS", "WARN") for step in metrics["journeyStrip"]))

    def test_get_lessons_preserves_telugu_unicode_over_http(self):
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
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

    def test_10_thread_concurrent_duplicate_sync_burst_mutates_once(self):
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
        try:
            burst_cfg = {
                "workers": 10,
                "event_id": "unit-burst-001",
                "lesson_id": "EVS-G8-TE-001",
                "status": "completed",
                "note": "నీటి సంరక్షణ (burst).",
                "timestamp_utc": "2026-12-27T07:05:00Z",
                "expected_accepted": 1,
                "expected_deduplicated": 9,
            }
            res = r8._run_concurrent_burst(base_url, burst_cfg, "http://localhost:5173", timeout=3.0)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["accepted"], 1)
            self.assertEqual(res["deduplicated"], 9)
            self.assertEqual(res["serverErrors"], 0)
            self.assertEqual(res["networkErrors"], 0)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_malformed_json_missing_fields_and_405_return_clean_4xx_json(self):
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
        try:
            st_bad, headers_bad, raw_bad, _, err_bad = r8._http_request(
                f"{base_url}/api/sync", "POST", body_bytes=b"{broken json"
            )
            self.assertIsNone(err_bad)
            self.assertEqual(st_bad, 400)
            self.assertIn("application/json", r8._header_get_ci(headers_bad, "Content-Type").lower())
            self.assertIn("error", json.loads(raw_bad.decode("utf-8")))

            st_miss, _, raw_miss, _, err_miss = r8._http_request(
                f"{base_url}/api/progress", "POST", body_bytes=json.dumps({"status": "completed"}).encode("utf-8")
            )
            self.assertIsNone(err_miss)
            self.assertEqual(st_miss, 400)
            self.assertIn("error", json.loads(raw_miss.decode("utf-8")))

            st_405, _, raw_405, _, err_405 = r8._http_request(f"{base_url}/api/lessons", "DELETE")
            self.assertIsNone(err_405)
            self.assertEqual(st_405, 405)
            self.assertIn("error", json.loads(raw_405.decode("utf-8")))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_xss_script_payload_returned_safely_as_json(self):
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
        try:
            xss_note = "మానవ పోషణ <script>alert('xss')</script>"
            body = json.dumps(
                {
                    "event_id": "unit-xss-001",
                    "lesson_id": "SCI-G8-TE-003",
                    "status": "in_progress",
                    "note": xss_note,
                    "timestamp_utc": "2026-12-27T07:06:00Z",
                },
                ensure_ascii=False,
            ).encode("utf-8")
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
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
        try:
            body = json.dumps(
                {
                    "event_id": "unit-journey-001",
                    "lesson_id": "MATH-G8-EN-001",
                    "status": "completed",
                    "score": 2,
                    "max_score": 4,
                    "timestamp_utc": "2026-12-27T07:07:00Z",
                }
            ).encode("utf-8")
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
            self.assertTrue(len(ins["weak_topics"]) == 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_schema_drift_detector_flags_missing_keys_and_wrong_types(self):
        issues = r8.detect_schema_drift(
            payload={"count": True, "extra": 1},
            required_keys=["count", "lessons"],
            expected_types={"count": "int", "lessons": "list"},
        )
        self.assertTrue(any("Missing required key 'lessons'" in msg for msg in issues))
        self.assertTrue(any("Field 'count' expected int, got bool" in msg for msg in issues))

    def test_unreachable_live_base_url_fails_gracefully_with_bug_draft(self):
        metrics = r8.run_integration_suite(
            mode="live", base_url="http://127.0.0.1:1", timeout=0.4, write_outputs=False
        )
        self.assertEqual(metrics["mode"], "live")
        self.assertEqual(metrics["overallStatus"], "FAIL")
        self.assertGreater(metrics["failedChecks"], 0)
        self.assertGreater(len(metrics["bugDrafts"]), 0)
        self.assertIn("Bug Draft:", metrics["bugDrafts"][0])


if __name__ == "__main__":
    unittest.main()
