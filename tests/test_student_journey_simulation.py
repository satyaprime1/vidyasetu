"""Automated unit tests for scripts/simulate_student_journey.py."""

import re
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import simulate_student_journey as sim  # noqa: E402

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


class TestStudentJourneySimulation(unittest.TestCase):
    """Verify end-to-end offline-to-online student journey simulation invariants."""

    @classmethod
    def setUpClass(cls):
        cls.vault = sim.download_vault()
        cls.queue = sim.build_offline_event_queue(cls.vault)
        cls.sync_result = sim.sync_events(
            cls.queue, cls.vault["lessons"].keys(), cls.vault["questions"]
        )
        cls.insights = sim.compute_learning_insights(cls.vault, cls.sync_result)

    def test_offline_download_captures_valid_lessons_and_byte_footprint(self):
        self.assertEqual(self.vault["totalLessons"], 10)
        self.assertEqual(self.vault["totalQuizBankItems"], 24)
        self.assertGreater(self.vault["totalBytes"], 100000)
        self.assertEqual(len(self.vault["vaultEntries"]), 10)

    def test_duplicate_event_ids_suppressed_without_double_counting(self):
        self.assertEqual(self.sync_result["deduplicatedCount"], 2)
        self.assertEqual(
            self.sync_result["deduplicatedEventIds"],
            ["sim-evt-002", "sim-quiz-002"],
        )
        quiz_ids = [r["event_id"] for r in self.sync_result["quizRecords"]]
        self.assertEqual(len(quiz_ids), len(set(quiz_ids)))

    def test_malformed_payload_rejected_without_crashing_queue(self):
        self.assertEqual(self.sync_result["rejectedCount"], 1)
        reason = self.sync_result["rejected"][0]["reason"]
        self.assertIn("event_id", reason)

    def test_out_of_order_timestamps_resolve_deterministically(self):
        # sim-evt-003 (in_progress, 05:31Z) must NOT overwrite completed (05:32Z)
        self.assertEqual(
            self.sync_result["lessonState"]["SCI-G8-EN-001"]["status"],
            "completed",
        )
        # Reversing queue order must yield the exact same final state
        reversed_sync = sim.sync_events(
            list(reversed(self.queue)),
            self.vault["lessons"].keys(),
            self.vault["questions"],
        )
        self.assertEqual(
            reversed_sync["lessonState"],
            self.sync_result["lessonState"],
        )

    def test_learning_insights_accuracy_clamping_and_weak_topics(self):
        self.assertEqual(self.insights["completedCount"], 4)
        self.assertEqual(self.insights["completionPercent"], 40.0)
        self.assertGreaterEqual(self.insights["completionPercent"], 0.0)
        self.assertLessEqual(self.insights["completionPercent"], 100.0)
        self.assertIn("Linear Equations", self.insights["weakTopicsNeedingRevision"])
        self.assertAlmostEqual(
            self.insights["perTopicAccuracyPercent"]["Linear Equations"],
            33.33,
            places=2,
        )

    def test_bilingual_events_preserve_telugu_unicode_end_to_end(self):
        self.assertTrue(self.insights["teluguUnicodePreserved"])
        te_note = self.sync_result["lessonState"]["SCI-G8-TE-001"]["note"]
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(te_note))
        te_quiz_note = self.sync_result["lessonState"]["EVS-G8-TE-001"]["note"]
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(te_quiz_note))


if __name__ == "__main__":
    unittest.main()
