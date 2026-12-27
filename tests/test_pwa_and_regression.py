"""Automated unit tests for PWA/SW static auditor and QA regression tracker."""

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_pwa_readiness as pwa  # noqa: E402
import track_qa_regression as reg  # noqa: E402


class TestPwaAndRegression(unittest.TestCase):
    """Verify PWA/SW defect detection, regression tracking, and read-only safety."""

    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(pwa.FIXTURES_PATH.read_text(encoding="utf-8"))

    def test_valid_manifest_and_sw_fixtures_pass(self):
        m_ok, m_issues = pwa.audit_manifest(self.fixtures["validManifest"])
        s_ok, s_issues = pwa.audit_service_worker(self.fixtures["validServiceWorkerSource"])
        self.assertTrue(m_ok, m_issues)
        self.assertTrue(s_ok, s_issues)

    def test_faulty_manifest_and_sw_fixtures_caught(self):
        bm_ok, bm_issues = pwa.audit_manifest(self.fixtures["brokenManifest"])
        self.assertFalse(bm_ok)
        self.assertTrue(any("short_name" in i for i in bm_issues))
        self.assertTrue(any("icon" in i.lower() for i in bm_issues))

        fs_ok, fs_issues = pwa.audit_service_worker(self.fixtures["faultyServiceWorkerSource"])
        self.assertFalse(fs_ok)
        self.assertTrue(any("CDN" in i for i in fs_issues))
        self.assertTrue(any("offline fallback" in i.lower() for i in fs_issues))

    def test_regression_tracker_detects_test_drop_and_budget_breach(self):
        baseline = {
            "checksPassed": 10,
            "checksFailed": 0,
            "sampleDataMetrics": {
                "coreBundleBytes": 160000,
                "teluguUnicodeVerified": True,
                "externalUrlsFound": 0,
            },
        }
        regressed = {
            "checksPassed": 8,
            "checksFailed": 2,
            "sampleDataMetrics": {
                "coreBundleBytes": 600000,
                "teluguUnicodeVerified": False,
                "externalUrlsFound": 1,
            },
        }
        ok, rows = reg.compare_summary_to_baseline(baseline, regressed)
        self.assertFalse(ok)
        statuses = {r["metric"]: r["status"] for r in rows}
        self.assertEqual(statuses["Passing Checks"], "REGRESSED")
        self.assertEqual(statuses["Core Bundle (bytes, <=500KB)"], "REGRESSED")
        self.assertEqual(statuses["Telugu Unicode Verified"], "REGRESSED")
        self.assertEqual(statuses["External URLs Found"], "REGRESSED")

    def test_regression_tracker_reports_improved_when_checks_rise(self):
        baseline = {
            "checksPassed": 8,
            "checksFailed": 0,
            "sampleDataMetrics": {
                "coreBundleBytes": 160000,
                "teluguUnicodeVerified": True,
                "externalUrlsFound": 0,
            },
        }
        improved = {
            "checksPassed": 10,
            "checksFailed": 0,
            "sampleDataMetrics": {
                "coreBundleBytes": 160000,
                "teluguUnicodeVerified": True,
                "externalUrlsFound": 0,
            },
        }
        ok, rows = reg.compare_summary_to_baseline(baseline, improved)
        self.assertTrue(ok)
        statuses = {r["metric"]: r["status"] for r in rows}
        self.assertEqual(statuses["Passing Checks"], "IMPROVED")

    def test_pwa_audit_is_read_only_on_sample_data(self):
        before = hashlib.sha256(pwa.FIXTURES_PATH.read_bytes()).hexdigest()
        pwa.run_pwa_audit()
        after = hashlib.sha256(pwa.FIXTURES_PATH.read_bytes()).hexdigest()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
