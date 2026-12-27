"""Automated unit tests for Round 7 Final-Hour Conflict-Safe Sync QA (12 tests)."""

import json
import re
import sys
import unicodedata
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
    """Verify 5x replay, 10-event resume, 100-seed convergence, CRDT laws, NFC, 429, checkpoint, backpressure."""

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
        self.assertEqual(c_split.deduplicated, 3)

    def test_100_shuffled_event_orders_converge_to_identical_sha256_hash(self):
        s3 = self.fx["multiDeviceConflict"]
        events = (
            list(self.fx["interruptedMidBatch"]["events"])
            + list(s3["deviceA"])
            + list(s3["deviceB"])
            + list(s3["deviceC"])
            + list(self.fx["clientClockSkew"]["events"])
            + list(self.fx["quizScoreRegressionGuard"]["events"])
        )
        ok, passed, hashes = r7.verify_seed_convergence(self.valid_l, self.valid_q, events, seed_count=100)
        self.assertTrue(ok)
        self.assertEqual(passed, 100)
        self.assertEqual(len(hashes), 1)

    def test_crdt_idempotency_commutativity_and_associativity(self):
        s3 = self.fx["multiDeviceConflict"]
        da = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        da.ingest(s3["deviceA"], "A")
        db = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        db.ingest(s3["deviceB"], "B")
        dc = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        dc.ingest(s3["deviceC"], "C")

        # Idempotency
        self.assertEqual(r7.hash_state(r7.merge_states(da.state, da.state)), r7.hash_state(da.state))
        # Commutativity
        self.assertEqual(r7.hash_state(r7.merge_states(da.state, db.state)), r7.hash_state(r7.merge_states(db.state, da.state)))
        # Associativity
        left = r7.merge_states(r7.merge_states(da.state, db.state), dc.state)
        right = r7.merge_states(da.state, r7.merge_states(db.state, dc.state))
        self.assertEqual(r7.hash_state(left), r7.hash_state(right))

    def test_telugu_nfc_and_nfd_normalize_identically(self):
        base = self.fx["teluguUnicodeNormalizationPair"]["baseNote"]
        nfc = unicodedata.normalize("NFC", base)
        nfd = unicodedata.normalize("NFD", base)
        self.assertEqual(r7.normalize_nfc(nfc), r7.normalize_nfc(nfd))
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(r7.normalize_nfc(nfd)))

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
        s7 = self.fx["corruptedSyncBatch"]
        bad_events = r7.materialize_corrupted_batch(s7["events"], s7["oversizedNoteLength"])
        cert = r7.R7SyncCertifier(self.valid_l, self.valid_q)
        cert.ingest(bad_events, "R7-SYNC-007")
        self.assertEqual(cert.accepted, 2)
        self.assertEqual(len(cert.rejected), 6)
        rules = {r["rule"] for r in cert.rejected}
        self.assertIn("ERR_NULL_PAYLOAD", rules)
        self.assertIn("ERR_MISSING_EVENT_ID", rules)
        self.assertIn("ERR_BAD_TIMESTAMP", rules)
        self.assertIn("ERR_INVALID_TYPE", rules)
        self.assertIn("ERR_UNKNOWN_LESSON", rules)
        self.assertIn("ERR_OVERSIZED_NOTE", rules)

    def test_truncated_checkpoint_recovers_safely(self):
        ok, state, code = r7.recover_checkpoint(self.fx["checkpointAndBackpressure"]["truncatedCheckpointRaw"])
        self.assertFalse(ok)
        self.assertEqual(code, "RECOVERED_FROM_TRUNCATED_CHECKPOINT")
        self.assertEqual(state["pending"], [])

    def test_queue_backpressure_triggers_warning_without_dropping_events(self):
        ok, info = r7.check_backpressure(self.fx["checkpointAndBackpressure"])
        self.assertTrue(ok)
        self.assertTrue(info["warningTriggered"])
        self.assertTrue(info["zeroSilentDrops"])
        self.assertEqual(info["status"], "WARN_SAFE")

    def test_http_429_retry_after_and_503_backoff_respect_cap(self):
        ok, detail = r7.validate_retry_backoff(self.fx["retryBackoffSchedule"])
        self.assertTrue(ok)
        self.assertIn("429", detail)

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
