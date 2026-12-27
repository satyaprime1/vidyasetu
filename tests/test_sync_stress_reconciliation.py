"""Automated unit tests for Conflict-Safe Sync Stress reconciliation."""

import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import simulate_sync_engine_qa as sqa  # noqa: E402

STRESS_PATH = ROOT_DIR / "sample_data" / "sync_stress_scenarios.json"
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


class TestSyncStressReconciliation(unittest.TestCase):
    """Verify idempotency, convergence, partial-batch isolation, clock skew, and Unicode integrity."""

    @classmethod
    def setUpClass(cls):
        cls.valid_lessons, cls.valid_questions = sqa.load_reference_ids()
        cls.doc = json.loads(STRESS_PATH.read_text(encoding="utf-8"))
        cls.batches = cls.doc["batches"]

    def test_resending_synced_batch_produces_zero_new_mutations(self):
        engine = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        batch1 = self.batches[0]
        engine.process_batches([batch1])
        first_ids = set(engine.seen_event_ids)
        first_state = copy.deepcopy(engine.lesson_state)

        # Re-send the exact same batch
        engine.process_batches([batch1])
        self.assertEqual(engine.seen_event_ids, first_ids)
        self.assertEqual(engine.lesson_state, first_state)
        self.assertEqual(engine.summary()["deduplicated"], len(batch1["events"]))

    def test_out_of_order_events_converge_to_same_final_state(self):
        events = list(self.batches[0]["events"]) + list(self.batches[2]["events"])
        eng_fwd = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        eng_fwd.process_batches([{"batchId": "fwd", "events": events}])

        eng_rev = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        eng_rev.process_batches([{"batchId": "rev", "events": list(reversed(events))}])

        # Compare status and best quiz score convergence across opposite arrival orders
        for lid in eng_fwd.lesson_state:
            self.assertEqual(
                eng_fwd.lesson_state[lid]["status"],
                eng_rev.lesson_state[lid]["status"],
            )
        self.assertEqual(eng_fwd.quiz_best, eng_rev.quiz_best)

    def test_partial_batch_commits_valid_siblings_and_isolates_bad_records(self):
        engine = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        engine.process_batches([self.batches[3]])
        sm = engine.summary()
        self.assertEqual(sm["accepted"], 5)
        self.assertEqual(sm["rejected"], 6)
        self.assertIn("MATH-G8-TE-001", engine.lesson_state)
        self.assertIn("EVS-G8-EN-001", engine.lesson_state)

    def test_clock_skew_and_tied_timestamps_resolve_deterministically(self):
        engine = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        engine.process_batches([self.batches[0], self.batches[2]])
        # Monotonic status keeps completed despite +10m skewed in_progress event
        self.assertEqual(engine.lesson_state["SCI-G8-TE-001"]["status"], "completed")
        # Tie-break at 06:25:00Z picks str-020 over str-019 deterministically
        self.assertIn("చివరి విజేత", engine.lesson_state["MATH-G8-TE-001"]["note"])
        # Quiz best score stays 3 even when lower retries arrive
        self.assertEqual(engine.quiz_best["MATH-G8-EN-001"], 3)

    def test_telugu_unicode_notes_survive_queue_retry_reconciliation(self):
        engine = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        engine.process_batches(self.batches)
        te_note = engine.lesson_state["EVS-G8-TE-001"]["note"]
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(te_note))
        self.assertIn("బిందు సేద్యం", te_note)
        self.assertIn("<100% verify & save>", te_note)

    def test_dead_letter_events_include_reason_codes(self):
        engine = sqa.SyncEngineSimulator(self.valid_lessons, self.valid_questions)
        engine.process_batches(self.batches)
        self.assertGreaterEqual(len(engine.dead_letter), 6)
        for item in engine.dead_letter:
            self.assertTrue(item["reasonCode"].startswith("ERR_"))
            self.assertTrue(item["detail"].strip())


if __name__ == "__main__":
    unittest.main()
