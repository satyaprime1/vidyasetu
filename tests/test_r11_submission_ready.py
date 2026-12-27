"""Round 11 Upgraded Clean-Room Submission & Pitch Cockpit Unit Tests (stdlib unittest only)."""

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import verify_r11_submission_ready as r11  # noqa: E402


class TestR11SubmissionReady(unittest.TestCase):
    def test_rehearsal_fixture_loads_utf8_with_24_qa_and_8_playbooks(self):
        path = ROOT_DIR / "sample_data" / "r11_judge_qa_and_rehearsal.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(data["isIllustrativeQaData"])
        self.assertEqual(len(data["judgeQaCards"]), 24)
        self.assertEqual(len(data["recoveryPlaybooks"]), 8)
        self.assertGreaterEqual(len(data["submissionChecklist"]), 6)
        for card in data["judgeQaCards"]:
            for key in ("id", "category", "question", "concise_answer", "follow_up_trap", "follow_up_answer", "evidence_file", "verification_command"):
                self.assertTrue(card.get(key), f"Missing {key} in {card.get('id')}")
            self.assertNotIn("\\", card["evidence_file"])

    def test_clean_room_zip_passes_valid_html_json_and_telugu_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "good.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr(
                    "docs/index.html",
                    "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'><title>OK</title></head>"
                    "<body><a href='sub.html'>Sub</a><p>కిరణజన్య సంయోగక్రియ</p></body></html>",
                )
                zf.writestr(
                    "docs/sub.html",
                    "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'><title>Sub</title></head><body>OK</body></html>",
                )
                zf.writestr("sample_data/ok.json", json.dumps({"note": "తెలుగు"}, ensure_ascii=False))
            res = r11.audit_clean_room_zip(zpath)
            self.assertEqual(res["status"], "PASS")
            self.assertTrue(res["subprocessOk"])
            self.assertTrue(res["archiveSecuritySafe"])
            self.assertEqual(res["htmlChecked"], 2)
            self.assertEqual(res["jsonChecked"], 1)
            self.assertTrue(res["teluguRoundTripOk"])

    def test_zip_slip_gate_rejects_traversal_and_absolute_paths(self):
        self.assertTrue(r11.is_unsafe_zip_member("../evil.txt"))
        self.assertTrue(r11.is_unsafe_zip_member("/etc/passwd"))
        self.assertTrue(r11.is_unsafe_zip_member("C:\\evil.txt"))
        self.assertFalse(r11.is_unsafe_zip_member("docs/r10-judge-command-center.html"))

        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "slip.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("../evil.txt", "pwn")
            res = r11.audit_clean_room_zip(zpath)
            self.assertEqual(res["status"], "FAIL")
            self.assertFalse(res["zipSlipSafe"])
            self.assertGreater(res["zipSlipEntries"], 0)

    def test_archive_security_rejects_symlinks_collisions_and_zip_bombs(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Symlink mode bits
            z_sym = Path(tmp) / "sym.zip"
            with zipfile.ZipFile(z_sym, "w") as zf:
                zi = zipfile.ZipInfo("docs/link")
                zi.external_attr = 0o120777 << 16
                zf.writestr(zi, "/etc/passwd")
            r_sym = r11.audit_clean_room_zip(z_sym)
            self.assertEqual(r_sym["status"], "FAIL")
            self.assertGreater(r_sym["symlinkEntries"], 0)

            # Case-insensitive collision
            z_col = Path(tmp) / "col.zip"
            with zipfile.ZipFile(z_col, "w") as zf:
                zf.writestr("docs/Report.md", "A")
                zf.writestr("docs/report.md", "B")
                zf.writestr("sample_data/ok.json", '{"note":"తెలుగు"}')
            r_col = r11.audit_clean_room_zip(z_col)
            self.assertEqual(r_col["status"], "FAIL")
            self.assertGreater(r_col["collisionEntries"], 0)

            # Extreme compression ratio (>100:1)
            z_bomb = Path(tmp) / "bomb.zip"
            with zipfile.ZipFile(z_bomb, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("docs/zeros.txt", "0" * 120000)
            r_bomb = r11.audit_clean_room_zip(z_bomb)
            self.assertEqual(r_bomb["status"], "FAIL")
            self.assertGreater(r_bomb["bombEntries"], 0)

    def test_clean_room_zip_catches_cdn_missing_title_backslash_broken_link_and_pycache(self):
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "bad.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr(
                    "docs/bad.html",
                    "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'></head>"
                    "<body><a href='sub\\missing.html'>Missing</a><script src='https://cdn.example.com/a.js'></script></body></html>",
                )
                zf.writestr("scripts/__pycache__/x.cpython-315.pyc", b"123")
            res = r11.audit_clean_room_zip(zpath)
            self.assertEqual(res["status"], "FAIL")
            self.assertGreater(res["externalUrls"], 0)
            self.assertGreater(res["backslashHrefs"], 0)
            self.assertGreater(res["brokenLinks"], 0)
            self.assertGreater(res["pycacheEntries"], 0)
            self.assertTrue(any("missing <title>" in f for f in res["failures"]))

    def test_r10_immutability_helper_catches_single_byte_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "metric.json"
            target.write_text('{"status":"PASS"}', encoding="utf-8")
            mpath = root / "r10-manifest.json"
            mpath.write_text(json.dumps({"artifactHashes": {"metric.json": hashlib.sha256(target.read_bytes()).hexdigest()}}), encoding="utf-8")
            self.assertEqual(r11.check_r10_manifest_immutability(mpath, root)["status"], "PASS")
            target.write_text('{"status":"FAIL"}', encoding="utf-8")
            tampered = r11.check_r10_manifest_immutability(mpath, root)
            self.assertEqual(tampered["status"], "FAIL")
            self.assertEqual(tampered["tampered"], 1)

    def test_evidence_path_validator_flags_missing_and_backslash(self):
        res = r11.check_evidence_paths(
            [
                {"id": "BAD-1", "evidence_file": "docs/does-not-exist-999.md"},
                {"id": "BAD-2", "evidence_file": "docs\\r10-final-qa-certificate.md"},
            ],
            ROOT_DIR,
        )
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual(len(res["missing"]), 1)
        self.assertEqual(len(res["backslashPaths"]), 1)

    def test_sensitive_filename_and_secret_scanner(self):
        self.assertTrue(r11.is_sensitive_filename(".env"))
        self.assertTrue(r11.is_sensitive_filename("secrets/private.key"))
        self.assertFalse(r11.is_sensitive_filename("docs/r10-release-manifest.json"))
        self.assertGreater(r11.scan_secret_values('k="AIza' + "SyA1b2C3d4E5f6G7h8I9j0K1" + '"'), 0)
        clean_lessons = (ROOT_DIR / "sample_data" / "lessons.json").read_text(encoding="utf-8")
        self.assertEqual(r11.scan_secret_values(clean_lessons), 0)

    def test_full_r11_submission_audit_passes(self):
        audit = r11.run_submission_audit(write_outputs=False, check_r10_hashes=False)
        self.assertEqual(audit["overallStatus"], "PASS")
        self.assertEqual(audit["goNoGoStatus"], "GO FOR SUBMISSION")
        self.assertEqual(audit["evidenceIntegrity"]["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
