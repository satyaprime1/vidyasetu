"""Round 10 Final Release Freeze Unit Tests (Python stdlib unittest only)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import verify_r10_release_freeze as r10  # noqa: E402


class TestR10ReleaseFreeze(unittest.TestCase):
    def test_release_manifest_exists_and_has_valid_sha256_hashes(self):
        manifest_path = ROOT_DIR / "docs" / "r10-release-manifest.json"
        if not manifest_path.exists():
            r10.run_freeze_audit(write_outputs=True, run_runner=False)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["releaseFingerprintSha256"]), 64)
        self.assertEqual(manifest["secretsFound"], 0)
        self.assertEqual(manifest["htmlExternalUrlsTotal"], 0)
        for rel, digest in manifest["artifactHashes"].items():
            self.assertEqual(len(digest), 64, f"Invalid SHA-256 for {rel}")

    def test_html_offline_scanner_flags_external_url_missing_title_and_broken_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_html = (
                "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'></head>"
                "<body><a href='missing-page.html'>Broken</a>"
                "<script src='https://cdn.example.com/lib.js'></script></body></html>"
            )
            issues = r10.audit_html_content(bad_html, tmp)
            self.assertTrue(any("external URL" in msg for msg in issues))
            self.assertTrue(any("Missing <title>" in msg for msg in issues))
            self.assertTrue(any("Broken relative link" in msg for msg in issues))

    def test_traceability_checker_flags_missing_reference_cleanly(self):
        rows, issues = r10.check_traceability(
            [{"pillar": "Broken Pillar", "round": "R99", "fixture": "nope.json", "verifier": "nope.py", "test": "nope.py", "metric": "nope.json", "dashboard": "nope.html"}],
            ROOT_DIR,
        )
        self.assertEqual(rows[0]["status"], "FAIL")
        self.assertEqual(len(issues), 1)

    def test_determinism_comparator_ignores_timestamps_and_flags_changes(self):
        r_same = r10.compare_deterministic_payloads(
            {"generatedUtc": "2026-01-01T00:00:00Z", "score": 100},
            {"generatedUtc": "2026-12-27T12:00:00Z", "score": 100},
        )
        self.assertTrue(r_same["match"])
        r_diff = r10.compare_deterministic_payloads({"score": 100}, {"score": 99})
        self.assertFalse(r_diff["match"])

    def test_secret_scanner_flags_api_key_without_false_positive(self):
        bad = 'token="AIza' + "SyA1b2C3d4E5f6G7h8I9j0K1" + '"'
        self.assertGreater(r10.scan_secrets(bad), 0)
        clean_lessons = (ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8")
        self.assertEqual(r10.scan_secrets(clean_lessons), 0)

    def test_all_sample_data_json_files_load_utf8_cleanly(self):
        files = sorted((ROOT_DIR / "sample_data").glob("*.json"))
        self.assertGreaterEqual(len(files), 13)
        for jf in files:
            data = json.loads(jf.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)

    def test_release_fingerprint_changes_when_artifact_hash_changes(self):
        fp1 = r10.compute_release_fingerprint({"a.json": "1" * 64, "b.json": "2" * 64})
        fp2 = r10.compute_release_fingerprint({"a.json": "3" * 64, "b.json": "2" * 64})
        self.assertNotEqual(fp1, fp2)

    def test_verify_manifest_passes_clean_and_catches_single_byte_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "metric.json"
            target.write_text('{"ok":true}', encoding="utf-8")
            mpath = root / "manifest.json"
            mpath.write_text(json.dumps({"artifactHashes": {"metric.json": r10._sha256_file(target)}}), encoding="utf-8")
            self.assertEqual(r10.verify_manifest_integrity(mpath, root)["overallStatus"], "PASS")
            target.write_text('{"ok":false}', encoding="utf-8")
            tampered = r10.verify_manifest_integrity(mpath, root)
            self.assertEqual(tampered["overallStatus"], "FAIL")
            self.assertEqual(tampered["tampered"], 1)


if __name__ == "__main__":
    unittest.main()
