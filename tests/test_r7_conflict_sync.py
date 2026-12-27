"""Automated unit tests for Round 7 Enhanced Conflict-Safe Sync QA."""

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
    """Verify 5x replay, drop/resume, 50-seed convergence, CRDT laws, backpressure, dead-letter & UTF-8."""

    @classmethod
    def setUpClass(cls):
        cls.valid_l, cls.valid_q = r7.load_ref_ids()
        cls.fx = json.loads(r7.FIXTURES_PATH.read_text(encoding="utf-8"))

    def test_5x_duplicate_replay_creates_zero_extra_mutations(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["duplicateReplayBurst"]["events"], "R7-SYNC-001")
        self.assertEqual(cert.accepted, 1)
        self.assertEqual(cert.deduplicated, 4)

    def test_mid_batch_drop_and_overlapping_resume_matches_uninterrupted_hash(self):
        mid = self.fx["interruptedMidBatch"]
        c_split = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_split.ingest(mid["events"][: mid["dropAfterIndex"]], "R7-SYNC-002")
        c_split.ingest(mid["events"][mid["overlapStartIndex"] :], "R7-SYNC-002")
        c_full = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_full.ingest(mid["events"], "R7-SYNC-002")
        self.assertEqual(c_split.canonical_hash(), c_full.canonical_hash())
        self.assertEqual(c_split.deduplicated, 2)

    def test_50_shuffled_event_orders_converge_to_identical_sha256_hash(self):
        events = (
            list(self.fx["interruptedMidBatch"]["events"])
            + list(self.fx["multiDeviceConflict"]["events"])
            + list(self.fx["clientClockSkew"]["events"])
            + list(self.fx["quizScoreRegressionGuard"]["events"])
        )
        ok, passed, hashes = r7.verify_seed_convergence(self.valid_l, self.valid_q, events, seed_count=50)
        self.assertTrue(ok)
        self.assertEqual(passed, 50)
        self.assertEqual(len(hashes), 1)

    def test_pairwise_commutativity_and_idempotent_self_merge(self):
        s3 = self.fx["multiDeviceConflict"]
        dev_a = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        dev_a.ingest([s3["events"][0], s3["events"][2]], "A")
        dev_b = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        dev_b.ingest([s3["events"][1], s3["events"][3]], "B")
        self.assertEqual(
            r7.hash_state(r7.merge_states(dev_a.state, dev_b.state)),
            r7.hash_state(r7.merge_states(dev_b.state, dev_a.state)),
        )
        self.assertEqual(
            r7.hash_state(r7.merge_states(dev_a.state, dev_a.state)),
            r7.hash_state(dev_a.state),
        )

    def test_late_lower_score_quiz_retry_never_lowers_best_score(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["quizScoreRegressionGuard"]["events"], "R7-SYNC-005")
        self.assertEqual(cert.state["EVS-G8-EN-001"]["best_score"], 3)

    def test_same_millisecond_timestamp_ties_resolve_deterministically(self):
        tie_events = self.fx["clientClockSkew"]["events"][3:]
        c_fwd = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_fwd.ingest(tie_events, "R7-SYNC-004")
        c_rev = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        c_rev.ingest(list(reversed(tie_events)), "R7-SYNC-004")
        self.assertEqual(c_fwd.state["MATH-G8-EN-001"]["note"], c_rev.state["MATH-G8-EN-001"]["note"])
        self.assertIn("winner", c_fwd.state["MATH-G8-EN-001"]["note"])

    def test_poison_pill_records_isolated_without_blocking_valid_siblings(self):
        s6 = self.fx["corruptedSyncBatch"]
        bad_events = r7.materialize_corrupted_batch(s6["events"], s6["oversizedNoteLength"])
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(bad_events, "R7-SYNC-006")
        self.assertEqual(cert.accepted, 2)
        self.assertEqual(len(cert.rejected), 5)
        rules = {r["rule"] for r in cert.rejected}
        self.assertIn("ERR_NULL_PAYLOAD", rules)
        self.assertIn("ERR_MISSING_EVENT_ID", rules)
        self.assertIn("ERR_BAD_TIMESTAMP", rules)
        self.assertIn("ERR_UNKNOWN_LESSON", rules)
        self.assertIn("ERR_OVERSIZED_NOTE", rules)

    def test_queue_backpressure_triggers_warning_without_dropping_events(self):
        ok, info = r7.check_backpressure(self.fx["queueBackpressureTest"])
        self.assertTrue(ok)
        self.assertTrue(info["warningTriggered"])
        self.assertTrue(info["zeroSilentDrops"])
        self.assertEqual(info["status"], "WARN_SAFE")

    def test_telugu_unicode_notes_survive_byte_for_byte(self):
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(self.fx["bilingualUtf8Integrity"]["events"], "R7-SYNC-007")
        expected = self.fx["bilingualUtf8Integrity"]["expectedExactNote"]
        actual = cert.state["SCI-G8-TE-001"]["note"]
        self.assertEqual(actual.encode("utf-8"), expected.encode("utf-8"))
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(actual))

    def test_unreachable_base_url_returns_diagnostic_and_bug_draft(self):
        with patch("urllib.request.urlopen", side_effect=OSError("Connection refused")):
            m = r7.run_certification(base_url="http://127.0.0.1:9999")
        self.assertEqual(m["overallStatus"], "FAIL")
        self.assertEqual(m["liveSyncStatus"], "FAIL")
        self.assertIn("Connection refused", m["liveSyncError"])
        self.assertIn("Auto-Generated Bug Report Draft", m["bugReportDraft"])
        r7.run_certification(base_url=None)


if __name__ == "__main__":
    unittest.main()
