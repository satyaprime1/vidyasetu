"""Round 8 Live + Loopback HTTP Integration Unit Tests (Python stdlib unittest only)."""

import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import verify_r8_live_integration as r8  # noqa: E402


class TestR8LiveIntegration(unittest.TestCase):
    def test_loopback_suite_executes_and_passes_cleanly(self):
        metrics = r8.run_integration_suite(mode="loopback", write_outputs=False)
        self.assertEqual(metrics["mode"], "loopback")
        self.assertEqual(metrics["overallStatus"], "PASS")
        self.assertEqual(metrics["failedChecks"], 0)
        self.assertEqual(metrics["passedChecks"], metrics["totalChecks"])
        self.assertTrue(metrics["utf8TeluguOk"])
        self.assertTrue(metrics["corsHeadersOk"])
        self.assertTrue(metrics["idempotencyOk"])

    def test_get_lessons_preserves_telugu_unicode_over_http(self):
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
        try:
            status, headers, raw, _, err = r8._http_request(f"{base_url}/api/lessons", "GET")
            self.assertIsNone(err)
            self.assertEqual(status, 200)
            self.assertIn("utf-8", r8._header_get_ci(headers, "Content-Type").lower())
            payload = json.loads(raw.decode("utf-8"))
            self.assertTrue(r8._has_telugu_unicode(payload))
            self.assertEqual(payload["count"], 10)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_sync_duplicate_event_id_replay_over_http_is_idempotent(self):
        lessons = json.loads((ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8"))["lessons"]
        quizzes = json.loads((ROOT_DIR / "sample_data" / "quizzes.json").read_text(encoding="utf-8"))["questions"]
        server, thread, base_url = r8._create_reference_server(lessons, quizzes)
        try:
            body = json.dumps(
                {
                    "events": [
                        {
                            "event_id": "unit-dup-001",
                            "lesson_id": "SCI-G8-TE-001",
                            "status": "completed",
                            "timestamp_utc": "2026-12-27T06:40:00Z",
                        }
                    ]
                }
            ).encode("utf-8")
            st1, _, raw1, _, err1 = r8._http_request(f"{base_url}/api/sync", "POST", body_bytes=body)
            st2, _, raw2, _, err2 = r8._http_request(f"{base_url}/api/sync", "POST", body_bytes=body)
            self.assertIsNone(err1)
            self.assertIsNone(err2)
            self.assertEqual(st1, 200)
            self.assertEqual(st2, 200)
            p1 = json.loads(raw1.decode("utf-8"))
            p2 = json.loads(raw2.decode("utf-8"))
            self.assertEqual(p1["accepted"], 1)
            self.assertEqual(p2["accepted"], 0)
            self.assertEqual(p2["deduplicated"], 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_malformed_json_and_missing_fields_return_400_json(self):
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
            mode="live", base_url="http://127.0.0.1:1", timeout=0.5, write_outputs=False
        )
        self.assertEqual(metrics["mode"], "live")
        self.assertEqual(metrics["overallStatus"], "FAIL")
        self.assertGreater(metrics["failedChecks"], 0)
        self.assertGreater(len(metrics["bugDrafts"]), 0)
        self.assertIn("Bug Draft:", metrics["bugDrafts"][0])


if __name__ == "__main__":
    unittest.main()
