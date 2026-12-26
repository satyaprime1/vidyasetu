"""Automated unit tests for Local Progress Engine & persistence contracts."""

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCENARIOS_PATH = ROOT_DIR / "sample_data" / "progress_persistence_scenarios.json"
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


def compute_progress_percent(completed_lesson_ids, total_lessons):
    """Compute clamped progress percentage (0.0 to 100.0) from unique lesson IDs."""
    if not isinstance(total_lessons, int) or total_lessons <= 0:
        return 0.0
    unique_completed = {
        lid for lid in completed_lesson_ids if isinstance(lid, str) and lid.strip()
    }
    raw_pct = (len(unique_completed) / total_lessons) * 100.0
    return round(max(0.0, min(100.0, raw_pct)), 2)


def aggregate_quiz_scores(attempts):
    """Return (best_score, latest_score, average_score) for a list of attempt dicts."""
    if not attempts:
        return 0, 0, 0.0
    ordered = sorted(attempts, key=lambda a: (a["submittedAtUtc"], a["attemptId"]))
    scores = [a["score"] for a in ordered]
    return max(scores), scores[-1], round(sum(scores) / len(scores), 2)


def resolve_field_conflicts(records):
    """Resolve conflicting field updates deterministically by latest UTC timestamp, then event_id."""
    winners = {}
    for rec in records:
        field = rec["field"]
        candidate_key = (rec["timestamp_utc"], rec["event_id"])
        if field not in winners or candidate_key > winners[field][0]:
            winners[field] = (candidate_key, rec["value"])
    return {field: pair[1] for field, pair in winners.items()}


def validate_progress_payload(raw_or_dict):
    """Validate and parse a local progress/note payload without crashing."""
    if isinstance(raw_or_dict, str):
        try:
            payload = json.loads(raw_or_dict)
        except json.JSONDecodeError as exc:
            return False, f"Corrupted JSON: {exc}"
    elif isinstance(raw_or_dict, dict):
        payload = raw_or_dict
    else:
        return False, "Payload must be a JSON string or dict."

    lesson_id = payload.get("lesson_id")
    if not isinstance(lesson_id, str) or not lesson_id.strip():
        return False, "Missing or empty lesson_id."

    if "note" in payload:
        note = payload["note"]
        if not isinstance(note, str) or not note.strip():
            return False, "Empty or whitespace-only note."

    return True, None


class TestProgressPersistence(unittest.TestCase):
    """Verify progress clamping, quiz aggregations, deduplication, conflicts, and recovery."""

    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
        cls.scenarios = cls.doc["scenarios"]

    def test_fixtures_parse_cleanly_with_utf8_and_telugu_draft(self):
        self.assertTrue(self.doc["isIllustrativeFixture"])
        mid = self.scenarios["midLessonCheckpoint"]
        self.assertTrue(mid["survivesHardRefresh"])
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(mid["draftNote"]))

    def test_progress_percentage_clamped_within_0_to_100(self):
        fresh = self.scenarios["freshSession"]
        self.assertEqual(
            compute_progress_percent(fresh["completedLessonIds"], fresh["totalLessons"]),
            fresh["expectedProgressPercent"],
        )
        # Zero total lessons -> 0.0%
        self.assertEqual(compute_progress_percent(["SCI-G8-EN-001"], 0), 0.0)
        # Duplicate lesson IDs counted once
        self.assertEqual(
            compute_progress_percent(["SCI-G8-EN-001", "SCI-G8-EN-001", "SCI-G8-TE-001"], 10),
            20.0,
        )
        # Over-count clamped to 100.0%
        over = [f"L-{i}" for i in range(15)]
        self.assertEqual(compute_progress_percent(over, 10), 100.0)

    def test_quiz_best_latest_and_average_score_aggregations(self):
        multi = self.scenarios["multipleQuizAttempts"]
        best_s, latest_s, avg_s = aggregate_quiz_scores(multi["attempts"])
        self.assertEqual(best_s, multi["expectedBestScore"])
        self.assertEqual(latest_s, multi["expectedLatestScore"])
        self.assertEqual(avg_s, multi["expectedAverageScore"])

    def test_duplicate_event_id_suppression_prevents_double_counting(self):
        dup = self.scenarios["rapidDuplicateClicks"]
        seen_ids = set()
        accepted_lessons = []
        suppressed = 0
        for evt in dup["events"]:
            if evt["event_id"] in seen_ids:
                suppressed += 1
                continue
            seen_ids.add(evt["event_id"])
            accepted_lessons.append(evt["lesson_id"])

        self.assertEqual(len(accepted_lessons), dup["expectedAcceptedCount"])
        self.assertEqual(suppressed, dup["expectedSuppressedCount"])
        self.assertEqual(
            compute_progress_percent(accepted_lessons, dup["totalLessons"]),
            dup["expectedProgressPercent"],
        )

    def test_deterministic_timestamp_conflict_resolution(self):
        conflict = self.scenarios["timestampConflict"]
        resolved = resolve_field_conflicts(conflict["records"])
        self.assertEqual(resolved["status"], conflict["expectedWinningStatus"])
        self.assertEqual(resolved["note"], conflict["expectedWinningNote"])
        self.assertEqual(resolved["bookmark"], conflict["expectedWinningBookmark"])

    def test_corrupted_and_empty_payloads_rejected_safely(self):
        bad = self.scenarios["corruptedRecordRecovery"]
        ok_corrupt, err_corrupt = validate_progress_payload(bad["corruptedJson"])
        self.assertFalse(ok_corrupt)
        self.assertIn("Corrupted JSON", err_corrupt)

        ok_missing, err_missing = validate_progress_payload(bad["missingLessonIdPayload"])
        self.assertFalse(ok_missing)
        self.assertIn("lesson_id", err_missing)

        ok_empty, err_empty = validate_progress_payload(bad["emptyNotePayload"])
        self.assertFalse(ok_empty)
        self.assertIn("note", err_empty)


if __name__ == "__main__":
    unittest.main()
