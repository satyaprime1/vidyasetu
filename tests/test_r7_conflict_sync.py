"""Automated unit tests for Round 7 Conflict-Safe Sync QA & 20-seed convergence."""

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
    """Verify 5x replay, 8-event resume, 20-seed convergence, score guard, dead-letter, and UTF-8."""

    @classmethod
    def setUpClass(cls):
        cls.valid_l, cls.valid_q = r7.load_ref_ids()
        cls.fx = json.loads(r7.FIXTURES_PATH.read_text(encoding="utf-8"))

    def test_5x_duplicate_replay_creates_zero_extra_mutations(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["duplicateReplayBurst"]["events"], "R7-SYNC-001")
        self.assertEqual(cert.accepted, 1)
        self.assertEqual(cert.deduplicated, 4)

    def test_mid_batch_drop_and_overlapping_resume_matches_uninterrupted(self):
        mid = self.fx["interruptedMidBatch"]
        c_split = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_split.ingest(mid["events"][: mid["dropAfterIndex"]], "R7-SYNC-002")
        c_split.ingest(mid["events"][mid["overlapStartIndex"] :], "R7-SYNC-002")

        c_full = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_full.ingest(mid["events"], "R7-SYNC-002")
        self.assertEqual(c_split.canonical_hash(), c_full.canonical_hash())
        self.assertEqual(c_split.deduplicated, 2)

    def test_20_shuffled_event_orders_converge_to_identical_hash(self):
        events = (
            list(self.fx["interruptedMidBatch"]["events"])
            + list(self.fx["multiDeviceConflict"]["events"])
            + list(self.fx["quizScoreRegressionGuard"]["events"])
        )
        ok, passed, hashes = r7.verify_20_seed_convergence(self.valid_l, self.valid_q, events)
        self.assertTrue(ok)
        self.assertEqual(passed, 20)
        self.assertEqual(len(hashes), 1)

    def test_late_lower_score_quiz_retry_never_lowers_best_score(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["quizScoreRegressionGuard"]["events"], "R7-SYNC-005")
        self.assertEqual(cert.state["EVS-G8-EN-001"]["best_score"], 3)

    def test_tied_timestamps_resolve_deterministically(self):
        tie_events = self.fx["multiDeviceConflict"]["events"][2:]
        c_fwd = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_fwd.ingest(tie_events, "R7-SYNC-003")
        c_rev = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_rev.ingest(list(reversed(tie_events)), "R7-SYNC-003")
        self.assertEqual(c_fwd.state["SCI-G8-EN-003"]["note"], c_rev.state["SCI-G8-EN-003"]["note"])
        self.assertIn("from B", c_fwd.state["SCI-G8-EN-003"]["note"])

    def test_poison_pill_records_isolated_without_blocking_valid_siblings(self):
        bad_events = r7.materialize_corrupted_batch(
            self.fx["corruptedSyncBatch"]["events"],
            self.fx["corruptedSyncBatch"]["oversizedNoteLength"],
        )
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(bad_events, "R7-SYNC-006")
        self.assertEqual(cert.accepted, 2)
        self.assertEqual(len(cert.rejected), 5)
        self.assertIn("SCI-G8-EN-003", cert.state)
        self.assertIn("EVS-G8-TE-001", cert.state)

    def test_telugu_unicode_notes_survive_byte_for_byte(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["bilingualUtf8Integrity"]["events"], "R7-SYNC-007")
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
        r7.run_certification(base_url=None)


if __name__ == "__main__":
    unittest.main()
