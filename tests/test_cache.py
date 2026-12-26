"""Unit tests for AIResponseCache persistence and normalization."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai.cache import AIResponseCache, build_cache_key


class TestAICache(unittest.TestCase):
    """Verify cache key normalization, persistence, and corrupt-file safety."""

    def test_build_cache_key_normalizes_whitespace_and_case(self) -> None:
        k1 = build_cache_key("  What   is Force? ", "EN", "Explanation")
        k2 = build_cache_key("what is force?", "en", "explanation")
        self.assertEqual(k1, k2)

    def test_persists_to_disk_and_survives_reload(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_path = Path(tmpdir) / "responses.json"
            c1 = AIResponseCache(cache_path)
            c1.set("What is friction?", "en", "explanation", "Friction opposes motion.", "gemini-2.5-flash")

            c2 = AIResponseCache(cache_path)
            hit = c2.get("  what is friction? ", "en", "explanation")
            self.assertIsNotNone(hit)
            self.assertEqual(hit["response_text"], "Friction opposes motion.")

            c2.clear()
            c3 = AIResponseCache(cache_path)
            self.assertIsNone(c3.get("What is friction?", "en", "explanation"))

    def test_corrupt_cache_file_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_path = Path(tmpdir) / "corrupt.json"
            cache_path.write_text("{not valid json", encoding="utf-8")
            cache = AIResponseCache(cache_path)
            self.assertIsNone(cache.get("What is force?", "en", "explanation"))


if __name__ == "__main__":
    unittest.main()
