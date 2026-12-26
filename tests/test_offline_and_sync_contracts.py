"""Automated offline data contract and sync logic verification tests.

These tests verify VidyaSetu's Round 2 data contracts, UTF-8 / Telugu Unicode
integrity, validator rejection paths, and conflict-safe sync rules locally
using Python's standard library (zero external dependencies).
"""

import json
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

STATUS_PRECEDENCE = {
    "not_started": 0,
    "in_progress": 1,
    "completed": 2,
}


class OfflineSyncContractSimulator:
    """Reference contract helper verifying idempotency and conflict-safe merge rules."""

    def __init__(self):
        self.seen_event_ids = set()
        self.quiz_attempts = []
        self.lesson_status = {}  # lessonId -> (status, updatedAtUtc)

    def ingest_events(self, events):
        """Process a batch of sync events idempotently; reject malformed events."""
        accepted = 0
        deduplicated = 0
        for event in events:
            if not isinstance(event, dict):
                raise ValueError("Event must be an object.")
            for req in ("eventId", "lessonId", "eventType", "updatedAtUtc"):
                if not isinstance(event.get(req), str) or not event[req].strip():
                    raise ValueError(f"Missing or empty '{req}' in sync event.")

            event_id = event["eventId"]
            if event_id in self.seen_event_ids:
                deduplicated += 1
                continue
            self.seen_event_ids.add(event_id)
            accepted += 1

            lesson_id = event["lessonId"]
            if event["eventType"] == "quiz_attempt":
                self.quiz_attempts.append(event)
            elif event["eventType"] == "lesson_status":
                incoming_status = event.get("status", "")
                if incoming_status not in STATUS_PRECEDENCE:
                    raise ValueError(f"Invalid lesson status: {incoming_status}")
                incoming_ts = event["updatedAtUtc"]
                current = self.lesson_status.get(lesson_id)
                if current is None:
                    self.lesson_status[lesson_id] = (incoming_status, incoming_ts)
                else:
                    cur_status, cur_ts = current
                    cur_rank = STATUS_PRECEDENCE[cur_status]
                    inc_rank = STATUS_PRECEDENCE[incoming_status]
                    # Monotonic precedence wins; tie-break on latest UTC timestamp.
                    if inc_rank > cur_rank or (inc_rank == cur_rank and incoming_ts > cur_ts):
                        self.lesson_status[lesson_id] = (incoming_status, incoming_ts)
            else:
                raise ValueError(f"Unsupported eventType: {event['eventType']}")

        return {"accepted": accepted, "deduplicated": deduplicated}


class TestOfflineAndSyncContracts(unittest.TestCase):
    """Verify offline data contracts, sync idempotency, and malformed payload rejection."""

    def test_unique_event_id_prevents_duplicate_sync_ingestion(self):
        sim = OfflineSyncContractSimulator()
        batch = [
            {
                "eventId": "evt-001",
                "lessonId": "SCI-G8-EN-001",
                "eventType": "quiz_attempt",
                "updatedAtUtc": "2026-12-27T00:00:00Z",
                "score": 3,
            }
        ]
        first = sim.ingest_events(batch)
        second = sim.ingest_events(batch)
        self.assertEqual(first, {"accepted": 1, "deduplicated": 0})
        self.assertEqual(second, {"accepted": 0, "deduplicated": 1})
        self.assertEqual(len(sim.quiz_attempts), 1)

    def test_out_of_order_timestamps_respect_monotonic_precedence(self):
        sim = OfflineSyncContractSimulator()
        # Newer completion arrives first, older in_progress arrives later.
        sim.ingest_events(
            [
                {
                    "eventId": "evt-102",
                    "lessonId": "MATH-G8-EN-001",
                    "eventType": "lesson_status",
                    "status": "completed",
                    "updatedAtUtc": "2026-12-27T00:10:00Z",
                },
                {
                    "eventId": "evt-101",
                    "lessonId": "MATH-G8-EN-001",
                    "eventType": "lesson_status",
                    "status": "in_progress",
                    "updatedAtUtc": "2026-12-27T00:05:00Z",
                },
            ]
        )
        self.assertEqual(
            sim.lesson_status["MATH-G8-EN-001"],
            ("completed", "2026-12-27T00:10:00Z"),
        )

    def test_sync_rejects_empty_or_missing_event_fields(self):
        sim = OfflineSyncContractSimulator()
        with self.assertRaises(ValueError):
            sim.ingest_events([{"eventId": "", "lessonId": "SCI-G8-EN-001"}])
        with self.assertRaises(ValueError):
            sim.ingest_events([{"eventId": "evt-x", "lessonId": "SCI-G8-EN-001", "eventType": "lesson_status", "status": "unknown", "updatedAtUtc": "2026-12-27T00:00:00Z"}])

    def test_utf8_and_telugu_unicode_integrity_in_sample_data(self):
        lessons_ok, _ = validate_lessons.validate_lessons_file(LESSONS_PATH)
        self.assertTrue(lessons_ok)
        if QUIZZES_PATH.exists():
            quizzes_ok, _ = validate_quizzes.validate_quizzes_file(QUIZZES_PATH, LESSONS_PATH)
            self.assertTrue(quizzes_ok)

    def test_malformed_json_rejected_by_validators(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "bad.json"
            bad_file.write_text("{not valid json", encoding="utf-8")

            ok_l, msgs_l = validate_lessons.validate_lessons_file(bad_file)
            self.assertFalse(ok_l)
            self.assertTrue(any("Invalid JSON" in m for m in msgs_l))

            ok_q, msgs_q = validate_quizzes.validate_quizzes_file(bad_file, LESSONS_PATH)
            self.assertFalse(ok_q)
            self.assertTrue(any("Invalid JSON" in m for m in msgs_q))

    def test_missing_fields_and_empty_values_rejected_by_validators(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            incomplete_lessons = tmp_dir / "incomplete_lessons.json"
            incomplete_lessons.write_text(
                json.dumps(
                    {
                        "schemaVersion": "1.0.0",
                        "dataset": "Test",
                        "isIllustrativeSample": True,
                        "contentNotice": "Test",
                        "offlineReady": True,
                        "externalDependencies": [],
                        "lessons": [{"lessonId": ""}],
                    }
                ),
                encoding="utf-8",
            )
            ok_l, _ = validate_lessons.validate_lessons_file(incomplete_lessons)
            self.assertFalse(ok_l)

            incomplete_quizzes = tmp_dir / "incomplete_quizzes.json"
            incomplete_quizzes.write_text(
                json.dumps(
                    {
                        "schemaVersion": "1.0.0",
                        "dataset": "Test",
                        "isIllustrativeSample": True,
                        "contentNotice": "Test",
                        "offlineReady": True,
                        "externalDependencies": [],
                        "questions": [{"questionId": "Q1", "question": ""}],
                    }
                ),
                encoding="utf-8",
            )
            ok_q, _ = validate_quizzes.validate_quizzes_file(incomplete_quizzes, LESSONS_PATH)
            self.assertFalse(ok_q)


if __name__ == "__main__":
    unittest.main()
