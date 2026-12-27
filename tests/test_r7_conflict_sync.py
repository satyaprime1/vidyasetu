"""Automated unit tests for Round 7 Conflict-Safe Sync QA."""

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

import verify_r7_conflict_sync as r7  # noqa: E402

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


class TestR7ConflictSync(unittest.TestCase):
    """Verify 5x replay idempotency, mid-batch resume, multi-device edits, UTF-8, and live error handling."""

    @classmethod
    def setUpClass(cls):
        cls.valid_l, cls.valid_q = r7.load_ref_ids()
        cls.fx = json.loads(r7.FIXTURES_PATH.read_text(encoding="utf-8"))

    def test_5x_duplicate_replay_creates_zero_extra_mutations(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["duplicateReplayBurst"]["events"])
        self.assertEqual(cert.accepted, 1)
        self.assertEqual(cert.deduplicated, 4)

    def test_mid_batch_drop_and_overlapping_resume_matches_uninterrupted(self):
        mid = self.fx["interruptedMidBatch"]
        c_split = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_split.ingest(mid["events"][: mid["dropAfterIndex"]])
        c_split.ingest(mid["events"][mid["overlapStartIndex"] :])

        c_full = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_full.ingest(mid["events"])

        self.assertEqual(c_split.state, c_full.state)
        self.assertEqual(c_split.deduplicated, 1)

    def test_multi_device_edits_resolve_deterministically(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["multiDeviceConflict"]["events"])
        self.assertEqual(cert.state["SCI-G8-EN-002"]["status"], "completed")
        self.assertIn("Device B", cert.state["SCI-G8-EN-002"]["note"])
        self.assertIn("from B", cert.state["SCI-G8-EN-003"]["note"])

    def test_malformed_envelopes_never_block_valid_siblings(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["corruptedSyncBatch"]["events"])
        self.assertEqual(cert.accepted, 2)
        self.assertEqual(len(cert.rejected), 3)
        self.assertIn("SCI-G8-EN-003", cert.state)
        self.assertIn("EVS-G8-TE-001", cert.state)

    def test_telugu_unicode_notes_survive_byte_for_byte(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["bilingualUtf8Integrity"]["events"])
        expected = self.fx["bilingualUtf8Integrity"]["expectedExactNote"]
        actual = cert.state["SCI-G8-TE-001"]["note"]
        self.assertEqual(actual.encode("utf-8"), expected.encode("utf-8"))
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(actual))

    def test_unreachable_base_url_fails_gracefully(self):
        with patch("urllib.request.urlopen", side_effect=OSError("Connection refused")):
            m = r7.run_certification(base_url="http://127.0.0.1:9999")
        self.assertEqual(m["overallStatus"], "FAIL")
        self.assertEqual(m["liveSyncStatus"], "FAIL")
        self.assertIn("Connection refused", m["liveSyncError"])
        # Restore fixture-mode report for clean repo state
        r7.run_certification(base_url=None)


if __name__ == "__main__":
    unittest.main()
