"""Automated unit tests for scripts/run_api_smoke_tests.py."""

import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_api_smoke_tests as smoke  # noqa: E402

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


class TestApiSmokeRunner(unittest.TestCase):
    """Verify API contract spec, dry-run validation, error flags, Unicode, and live failures."""

    @classmethod
    def setUpClass(cls):
        cls.spec = json.loads(smoke.SPEC_PATH.read_text(encoding="utf-8"))

    def test_contract_spec_covers_all_six_core_endpoints(self):
        paths = [ep["path"] for ep in self.spec["endpoints"]]
        self.assertEqual(len(paths), 6)
        self.assertIn("/api/lessons", paths)
        self.assertIn("/api/lessons/SCI-G8-TE-001", paths)
        self.assertIn("/api/progress", paths)
        self.assertIn("/api/sync", paths)
        self.assertIn("/api/insights", paths)
        self.assertIn("/api/assistant", paths)

    def test_dry_run_mode_passes_every_contract_deterministically(self):
        report = smoke.run_smoke_tests(mode="dry-run")
        self.assertEqual(report["overallStatus"], "PASS")
        self.assertEqual(report["passedChecks"], 6)
        self.assertEqual(report["failedChecks"], 0)

    def test_missing_keys_and_mismatched_status_caught(self):
        ok_key, issues_key = smoke.validate_response_contract(200, {"count": 10}, [200], ["count", "lessons"])
        self.assertFalse(ok_key)
        self.assertTrue(any("lessons" in i for i in issues_key))

        ok_status, issues_status = smoke.validate_response_contract(500, {"lesson": {}}, [200], ["lesson"])
        self.assertFalse(ok_status)
        self.assertTrue(any("500" in i for i in issues_status))

    def test_invalid_or_empty_request_payloads_flagged(self):
        ok_prog, _ = smoke.validate_request_payload({"path": "/api/progress"}, {"status": "completed"})
        self.assertFalse(ok_prog)
        ok_ai, _ = smoke.validate_request_payload({"path": "/api/assistant"}, {"prompt": "   "})
        self.assertFalse(ok_ai)

    def test_telugu_unicode_survives_request_and_mock_response(self):
        lessons_doc = json.loads(smoke.LESSONS_PATH.read_text(encoding="utf-8"))
        lessons_by_id = {l["lessonId"]: l for l in lessons_doc["lessons"]}
        ai_ep = next(ep for ep in self.spec["endpoints"] if ep["path"] == "/api/assistant")
        status, body = smoke.build_dry_run_mock(ai_ep, lessons_by_id)
        self.assertEqual(status, 200)
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(ai_ep["sample_request"]["prompt"]))
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(body["answer"]))

    def test_unreachable_live_url_returns_clean_diagnostic_failure(self):
        with patch("urllib.request.urlopen", side_effect=OSError("Connection refused")):
            report = smoke.run_smoke_tests(mode="live", base_url="http://127.0.0.1:9999", timeout=0.5)
        self.assertEqual(report["overallStatus"], "FAIL")
        self.assertEqual(report["failedChecks"], 6)
        self.assertTrue(any("Connection refused" in r["issues"][0] for r in report["results"]))
        # Restore clean dry-run report artifacts for repo consistency
        smoke.run_smoke_tests(mode="dry-run")


if __name__ == "__main__":
    unittest.main()
