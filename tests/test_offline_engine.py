"""Unit tests for the 5-level offline intelligence engine."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai.cache_manager import AIResponseCache
from ai.context_manager import LearningContext
from ai.offline_engine import resolve_offline_hierarchy


class TestOfflineEngine(unittest.TestCase):
    """Verify all 5 levels of the offline assistance hierarchy."""

    def test_level_1_cache_takes_priority_over_other_levels(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AIResponseCache(Path(tmpdir) / "cache.json")
            ctx = LearningContext(class_level=8, subject="Science", lesson_id="BIO001")
            cache.set(
                "Explain photosynthesis",
                "te",
                "explanation",
                "Cached Telugu explanation",
                "gemini-2.5-flash",
                subject="Science",
                lesson_id="BIO001",
                context_fingerprint=ctx.context_fingerprint(),
            )

            res = resolve_offline_hierarchy(
                question="Explain photosynthesis",
                language="te",
                response_type="explanation",
                cache=cache,
                learning_context=ctx,
            )
            self.assertIsNotNone(res)
            self.assertEqual(res.source, "local_cache")
            self.assertFalse(res.is_generative)
            self.assertEqual(res.response, "Cached Telugu explanation")

    def test_level_2_relevant_cached_explanation_on_near_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AIResponseCache(Path(tmpdir) / "cache.json")
            ctx = LearningContext(class_level=8, subject="Science", lesson_id="BIO001")
            cache.set(
                "Explain plant cell structure and wall",
                "en",
                "explanation",
                "Plant cells have a rigid cell wall.",
                "gemini-2.5-flash",
                subject="Science",
                lesson_id="BIO001",
                context_fingerprint=ctx.context_fingerprint(),
            )
            res = resolve_offline_hierarchy(
                question="What is plant cell structure?",
                language="en",
                response_type="explanation",
                cache=cache,
                learning_context=ctx,
            )
            self.assertIsNotNone(res)
            self.assertEqual(res.source, "local_cache")
            self.assertIn("rigid cell wall", res.response)

    def test_level_2_downloaded_lesson_content(self) -> None:
        cache = AIResponseCache()
        ctx = LearningContext(class_level=8, subject="Science")
        lessons = [
            {
                "id": "PHY002",
                "title": "Sound",
                "summary": "Sound is produced by vibrating objects.",
                "content": {"sections": []},
            }
        ]
        res = resolve_offline_hierarchy(
            question="How is sound produced?",
            language="en",
            response_type="explanation",
            cache=cache,
            learning_context=ctx,
            downloaded_lessons=lessons,
        )
        self.assertIsNotNone(res)
        self.assertEqual(res.source, "local_content")
        self.assertIn("vibrating", res.response)

    def test_level_3_predefined_explanation(self) -> None:
        res = resolve_offline_hierarchy(
            question="What is friction?",
            language="te",
            response_type="explanation",
            cache=AIResponseCache(),
            learning_context=LearningContext(),
        )
        self.assertIsNotNone(res)
        self.assertEqual(res.source, "predefined")
        self.assertFalse(res.is_generative)
        self.assertIn("ఘర్షణ", res.response)

    def test_level_4_rule_based_guide(self) -> None:
        res = resolve_offline_hierarchy(
            question="How to find speed from distance and time?",
            language="en",
            response_type="step_by_step",
            cache=AIResponseCache(),
            learning_context=LearningContext(),
        )
        self.assertIsNotNone(res)
        self.assertEqual(res.source, "local_content")
        self.assertIn("Speed = Distance / Time", res.response)

    def test_level_5_no_match_returns_none(self) -> None:
        res = resolve_offline_hierarchy(
            question="Explain string theory",
            language="en",
            response_type="explanation",
            cache=AIResponseCache(),
            learning_context=LearningContext(),
        )
        self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main()
