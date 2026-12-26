"""Automated offline data contract and sync logic verification tests.

Validates VidyaSetu's offline/sync fixtures (sample_data/qa_sync_fixtures.json),
duplicate event_id detection, deterministic out-of-order timestamp sorting,
malformed payload rejection, UTF-8 / Telugu Unicode integrity, and quiz-to-lesson
cross-references using Python's standard unittest library.
"""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_lessons  # noqa: E402
import validate_quizzes  # noqa: E402

LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
FIXTURES_PATH = ROOT_DIR / "sample_data" / "qa_sync_fixtures.json"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")
STATUS_PRECEDENCE = {
    "not_started": 0,
    "in_progress": 1,
    "completed": 2,
}


class OfflineSyncContractValidator:
    """Reference contract helper verifying sync idempotency, ordering, and validation."""

    def __init__(self, valid_lesson_ids):
        self.valid_lesson_ids = set(valid_lesson_ids)
        self.seen_event_ids = set()
        self.accepted_events = []
        self.lesson_status = {}

    def validate_event(self, event):
        """Return (is_valid, error_reason) for a single sync event payload."""
        if not isinstance(event, dict):
            return False, "Payload must be a JSON object."
        for req in ("event_id", "lesson_id", "event_type", "status", "client_timestamp_utc"):
            val = event.get(req)
            if not isinstance(val, str) or not val.strip():
                return False, f"Missing or empty required field '{req}'."

        if event["lesson_id"] not in self.valid_lesson_ids:
            return False, f"Invalid lesson_id '{event['lesson_id']}'."

        if event["status"] not in STATUS_PRECEDENCE:
            return False, f"Invalid status '{event['status']}'."

        if event["event_type"] == "study_note":
            note = event.get("user_note")
            if not isinstance(note, str) or not note.strip():
                return False, "Empty or whitespace-only user_note is not allowed."

        return True, None

    def process_batch(self, events):
        """Process events deterministically by timestamp, deduplicating event_id."""
        sorted_events = sorted(
            events,
            key=lambda e: (e.get("client_timestamp_utc", ""), e.get("event_id", "")),
        )
        accepted = []
        duplicates = []
        rejected = []

        for event in sorted_events:
            ok, reason = self.validate_event(event)
            if not ok:
                rejected.append({"event": event, "reason": reason})
                continue

            event_id = event["event_id"]
            if event_id in self.seen_event_ids:
                duplicates.append(event_id)
                continue

            self.seen_event_ids.add(event_id)
            accepted.append(event)
            self.accepted_events.append(event)

            lesson_id = event["lesson_id"]
            inc_status = event["status"]
            inc_ts = event["client_timestamp_utc"]
            cur = self.lesson_status.get(lesson_id)
            if cur is None:
                self.lesson_status[lesson_id] = (inc_status, inc_ts)
            else:
                cur_status, cur_ts = cur
                cur_rank = STATUS_PRECEDENCE[cur_status]
                inc_rank = STATUS_PRECEDENCE[inc_status]
                if inc_rank > cur_rank or (inc_rank == cur_rank and inc_ts > cur_ts):
                    self.lesson_status[lesson_id] = (inc_status, inc_ts)

        return {
            "accepted": accepted,
            "duplicates": duplicates,
            "rejected": rejected,
        }


class TestOfflineAndSyncContracts(unittest.TestCase):
    """Verify QA sync fixtures, offline contracts, UTF-8/Telugu integrity, and cross-references."""

    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
        cls.lessons_data = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        cls.valid_lesson_ids = {l["lessonId"] for l in cls.lessons_data["lessons"]}

    def test_qa_sync_fixtures_load_cleanly_with_utf8(self):
        self.assertTrue(self.fixtures["isQaFixtureData"])
        self.assertIn("QA TEST FIXTURE DATA", self.fixtures["fixtureNotice"])
        self.assertEqual(set(self.fixtures["validLessonIds"]), self.valid_lesson_ids)
        te_event = self.fixtures["validCompletionEvents"][1]
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(te_event["user_note"]))

    def test_valid_completion_events_accepted(self):
        validator = OfflineSyncContractValidator(self.valid_lesson_ids)
        result = validator.process_batch(self.fixtures["validCompletionEvents"])
        self.assertEqual(len(result["accepted"]), 2)
        self.assertEqual(result["duplicates"], [])
        self.assertEqual(result["rejected"], [])

    def test_duplicate_event_id_detection_catches_exact_duplicates(self):
        validator = OfflineSyncContractValidator(self.valid_lesson_ids)
        result = validator.process_batch(self.fixtures["duplicateEventBatch"])
        self.assertEqual(len(result["accepted"]), 1)
        self.assertEqual(result["duplicates"], ["qa-evt-dup-100"])
        self.assertEqual(result["rejected"], [])

    def test_out_of_order_timestamp_sorting_is_deterministic(self):
        validator = OfflineSyncContractValidator(self.valid_lesson_ids)
        result = validator.process_batch(self.fixtures["outOfOrderTimestampBatch"])
        ordered_ids = [e["event_id"] for e in result["accepted"]]
        self.assertEqual(ordered_ids, ["qa-evt-ooo-001", "qa-evt-ooo-002", "qa-evt-ooo-003"])
        self.assertEqual(
            validator.lesson_status["EVS-G8-TE-001"],
            ("completed", "2026-12-27T00:25:00Z"),
        )

    def test_interrupted_batch_handles_partial_valid_and_invalid_records(self):
        validator = OfflineSyncContractValidator(self.valid_lesson_ids)
        result = validator.process_batch(self.fixtures["interruptedBatch"])
        self.assertEqual(len(result["accepted"]), 1)
        self.assertEqual(result["accepted"][0]["event_id"], "qa-evt-int-001")
        self.assertEqual(len(result["rejected"]), 1)
        self.assertIn("UNKNOWN-LESSON-999", result["rejected"][0]["reason"])

    def test_malformed_payloads_flagged_with_clear_error_reasons(self):
        validator = OfflineSyncContractValidator(self.valid_lesson_ids)
        payloads = [item["payload"] for item in self.fixtures["malformedPayloads"]]
        result = validator.process_batch(payloads)
        self.assertEqual(len(result["accepted"]), 0)
        self.assertEqual(len(result["rejected"]), 3)
        reasons = [r["reason"] for r in result["rejected"]]
        self.assertTrue(any("event_id" in r for r in reasons))
        self.assertTrue(any("NON-EXISTENT-000" in r for r in reasons))
        self.assertTrue(any("user_note" in r for r in reasons))

    def test_utf8_and_telugu_unicode_integrity_and_quiz_cross_references(self):
        lessons_ok, _ = validate_lessons.validate_lessons_file(LESSONS_PATH)
        self.assertTrue(lessons_ok)
        if QUIZZES_PATH.exists():
            quizzes_ok, _ = validate_quizzes.validate_quizzes_file(QUIZZES_PATH, LESSONS_PATH)
            self.assertTrue(quizzes_ok)
            quizzes_data = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
            for q in quizzes_data["questions"]:
                self.assertIn(q["lessonId"], self.valid_lesson_ids)

    def test_malformed_json_rejected_by_validators(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "bad.json"
            bad_file.write_text("{not valid json", encoding="utf-8")
            ok_l, _ = validate_lessons.validate_lessons_file(bad_file)
            ok_q, _ = validate_quizzes.validate_quizzes_file(bad_file, LESSONS_PATH)
            self.assertFalse(ok_l)
            self.assertFalse(ok_q)


if __name__ == "__main__":
    unittest.main()
