"""Automated unit tests for Accessibility, Telugu Typography & Low-Bandwidth Performance auditor."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_a11y_and_performance as a11y  # noqa: E402


class TestA11yAndPerformance(unittest.TestCase):
    """Verify synthetic defect detection, gzip/bandwidth math, and live docs/*.html audits."""

    def test_catches_missing_title_viewport_and_empty_button(self):
        bad_html = "<html><body><button></button></body></html>"
        res = a11y.audit_html_content(bad_html, "bad.html", sibling_dir=ROOT_DIR / "docs")
        self.assertEqual(res["status"], "FAIL")
        joined = " ".join(res["issues"])
        self.assertIn("missing or empty <title>", joined)
        self.assertIn("missing <meta name='viewport'>", joined)
        self.assertIn("button(s) without accessible label", joined)

    def test_flags_external_cdn_url_in_offline_html(self):
        cdn_html = (
            "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'>"
            "<title>CDN Test</title><style>body{font-family:sans-serif;}</style></head>"
            "<body><main><h1>Test</h1><script src='https://cdn.example.com/app.js'></script></main></body></html>"
        )
        res = a11y.audit_html_content(cdn_html, "cdn.html", sibling_dir=ROOT_DIR / "docs")
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual(res["externalUrlCount"], 1)

    def test_gzip_and_2g_3g_transfer_time_math_is_deterministic(self):
        sample = b"VidyaSetu offline content " * 200
        gz1 = a11y.gzip_size_bytes(sample)
        gz2 = a11y.gzip_size_bytes(sample)
        self.assertEqual(gz1, gz2)
        self.assertGreater(gz1, 0)
        self.assertLess(gz1, len(sample))

        t2g = a11y.estimate_transfer_seconds(gz1, a11y.SPEEDS_BYTES_PER_SEC["slow2g_50kbps"])
        t3g = a11y.estimate_transfer_seconds(gz1, a11y.SPEEDS_BYTES_PER_SEC["regular3g_400kbps"])
        self.assertGreater(t2g, t3g)
        self.assertGreater(t3g, 0)

    def test_all_actual_docs_html_files_pass_critical_a11y_and_offline_checks(self):
        html_files = sorted((ROOT_DIR / "docs").glob("*.html"))
        self.assertGreaterEqual(len(html_files), 6)
        for hf in html_files:
            res = a11y.audit_html_content(
                hf.read_text(encoding="utf-8"), hf.name, sibling_dir=ROOT_DIR / "docs"
            )
            self.assertEqual(
                res["status"],
                "PASS",
                f"A11y issues in {hf.name}: {res['issues']}",
            )
            self.assertEqual(res["externalUrlCount"], 0)

    def test_broken_local_links_detected_properly(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken_html = (
                "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'>"
                "<title>Links</title><style>body{font-family:sans-serif;}</style></head>"
                "<body><main><h1>Links</h1><a href='does-not-exist.html'>Missing</a></main></body></html>"
            )
            res = a11y.audit_html_content(broken_html, "links.html", sibling_dir=Path(tmp))
            self.assertEqual(res["status"], "FAIL")
            self.assertIn("does-not-exist.html", res["brokenLocalLinks"])


if __name__ == "__main__":
    unittest.main()
