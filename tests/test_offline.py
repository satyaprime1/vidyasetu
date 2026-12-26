"""Unit tests for offline learning assistance (predefined, lessons, rule-based)."""

from __future__ import annotations

import unittest

from ai.offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)


class TestOfflineAssistant(unittest.TestCase):
    """Verify offline Telugu/English lookup and rule-based study guides."""

    def test_predefined_explanation_supports_telugu_english_and_bilingual(self) -> None:
        te = find_predefined_explanation("What is a cell?", language="te")
        en = find_predefined_explanation("What is a cell?", language="en")
        bi = find_predefined_explanation("What is a cell?", language="bilingual")

        self.assertIsNotNone(te)
        self.assertIn("కణం", te)
        self.assertIsNotNone(en)
        self.assertIn("basic structural", en)
        self.assertIsNotNone(bi)
        self.assertIn("కణం", bi)
        self.assertIn("basic structural", bi)

    def test_rule_based_offline_help_for_step_by_step_problems(self) -> None:
        guide_en = rule_based_offline_help(
            "How to calculate speed from distance and time?",
            language="en",
            response_type="step_by_step",
        )
        guide_te = rule_based_offline_help(
            "వేగం ఎలా కనుగొనాలి?",
            language="te",
            response_type="step_by_step",
        )
        self.assertIsNotNone(guide_en)
        self.assertIn("Speed = Distance / Time", guide_en)
        self.assertIsNotNone(guide_te)
        self.assertIn("వేగం", guide_te)

    def test_expanded_class_8_science_and_math_offline_topics(self) -> None:
        self.assertIn("vibrating", find_predefined_explanation("How is sound produced?", language="en") or "")
        self.assertIn("పరావర్తనం", find_predefined_explanation("Explain reflection of light", language="te") or "")
        self.assertIn("Combustion", find_predefined_explanation("What is combustion?", language="en") or "")
        self.assertIn(
            "length x breadth",
            rule_based_offline_help("Find area of a rectangle", language="en", response_type="step_by_step") or "",
        )
        self.assertIn(
            "చరరాశి",
            rule_based_offline_help("Solve linear equation", language="te", response_type="step_by_step") or "",
        )

    def test_downloaded_lesson_search_returns_none_for_unmatched_query(self) -> None:
        lessons = [
            {
                "title": "Crop Production",
                "summary": "Methods of irrigation and harvesting.",
                "content": {"sections": []},
            }
        ]
        self.assertIsNone(search_downloaded_lessons("quantum physics", lessons, language="en"))
        match = search_downloaded_lessons("irrigation", lessons, language="en")
        self.assertIsNotNone(match)
        self.assertIn("irrigation", match)


if __name__ == "__main__":
    unittest.main()
