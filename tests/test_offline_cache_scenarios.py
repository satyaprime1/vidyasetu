"""Automated offline caching and failure-mode unit tests."""

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
SCENARIOS_PATH = ROOT_DIR / "sample_data" / "offline_cache_scenarios.json"

CORE_BUNDLE_BUDGET_BYTES = 500 * 1024
EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)


def parse_cached_lesson(raw_payload):
    """Safely parse a cached lesson JSON string without crashing."""
    try:
        obj = json.loads(raw_payload)
    except json.JSONDecodeError as exc:
        return False, None, f"Corrupted cache JSON: {exc}"
    if not isinstance(obj, dict) or "lessonId" not in obj:
        return False, None, "Malformed cached lesson object."
    return True, obj, None


def is_cache_stale(local_version, server_version):
    """Return True if local cached version differs from server version."""
    return str(local_version).strip() != str(server_version).strip()


class TestOfflineCacheScenarios(unittest.TestCase):
    """Verify cold-start offline reads, partial caches, corruption, version mismatch, and budget."""

    @classmethod
    def setUpClass(cls):
        cls.lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        cls.lessons_by_id = {l["lessonId"]: l for l in cls.lessons_doc["lessons"]}
        cls.scenarios = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))["scenarios"]

    def test_cold_start_offline_read_from_cached_lessons(self):
        cold = self.scenarios["coldStartOffline"]
        self.assertFalse(cold["networkOnline"])
        self.assertTrue(cold["serviceWorkerActive"])
        for lesson_id in cold["cachedLessonIds"]:
            self.assertIn(lesson_id, self.lessons_by_id)
            lesson = self.lessons_by_id[lesson_id]
            self.assertTrue(lesson["offlineReady"])
            self.assertFalse(lesson["requiresInternet"])
            self.assertGreater(lesson["estimated_size_bytes"], 0)

    def test_partial_cache_fallback_allows_lesson_without_quiz_bundle(self):
        partial = self.scenarios["partialCache"]
        self.assertFalse(partial["quizzesBundlePresent"])
        lesson = self.lessons_by_id[partial["cachedLessonIds"][0]]
        # Embedded practiceQuestions still allow offline self-check even if quizzes.json is absent.
        self.assertEqual(len(lesson["practiceQuestions"]), 3)
        self.assertTrue(lesson["summary"].strip())

    def test_corrupted_or_truncated_json_rejected_without_crashing(self):
        corrupt = self.scenarios["corruptedPayload"]
        ok, parsed, err = parse_cached_lesson(corrupt["rawCachedPayload"])
        self.assertFalse(ok)
        self.assertIsNone(parsed)
        self.assertIn("Corrupted cache JSON", err)

    def test_version_mismatch_flags_stale_local_cache(self):
        ver = self.scenarios["versionMismatch"]
        stale = is_cache_stale(ver["localVersion"], ver["serverVersion"])
        self.assertEqual(stale, ver["expectedStale"])
        self.assertTrue(stale)
        self.assertFalse(is_cache_stale("1.0.0", "1.0.0"))

    def test_storage_budget_quota_and_unique_lesson_ids(self):
        quota = self.scenarios["storageQuotaExceeded"]
        self.assertLess(quota["availableBytes"], quota["incomingLessonBytes"])

        core_bytes = LESSONS_PATH.stat().st_size + QUIZZES_PATH.stat().st_size
        self.assertLessEqual(core_bytes, CORE_BUNDLE_BUDGET_BYTES)

        lesson_ids = [l["lessonId"] for l in self.lessons_doc["lessons"]]
        self.assertEqual(len(lesson_ids), len(set(lesson_ids)))

    def test_zero_external_url_invariant_across_offline_content(self):
        for path in (LESSONS_PATH, QUIZZES_PATH, SCENARIOS_PATH):
            raw = path.read_text(encoding="utf-8")
            self.assertIsNone(
                EXTERNAL_URL_RE.search(raw),
                f"External URL found in {path.name}",
            )


if __name__ == "__main__":
    unittest.main()
