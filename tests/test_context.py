"""Unit tests for context-aware learning metadata and relevance checks."""

from __future__ import annotations

import unittest

from ai.context_manager import (
    LearningContext,
    build_context_from_dict,
    check_lesson_relevance,
    is_ambiguous_question,
    trim_conversation_history,
)


class TestContextManager(unittest.TestCase):
    """Verify lesson context validation, ambiguity detection, and relevance."""

    def test_lesson_based_vs_general_context_mode(self) -> None:
        general = LearningContext(class_level=8)
        lesson_based = LearningContext(class_level=8, subject="Science", lesson_id="BIO001")
        self.assertEqual(general.context_mode(), "general")
        self.assertEqual(lesson_based.context_mode(), "lesson_based")

    def test_invalid_class_level_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_context_from_dict({"class_level": 99})
        with self.assertRaises(ValueError):
            build_context_from_dict({"class_level": "eight"})

    def test_unrelated_question_flagged_against_lesson_content(self) -> None:
        relevant, reason = check_lesson_relevance(
            "What is the capital of France?",
            "Plant cells have a cell wall and chloroplasts for photosynthesis.",
        )
        self.assertFalse(relevant)
        self.assertEqual(reason, "outside_supplied_lesson")

    def test_ambiguous_question_detection(self) -> None:
        self.assertTrue(is_ambiguous_question("explain"))
        self.assertTrue(is_ambiguous_question("?"))
        self.assertFalse(is_ambiguous_question("Explain cell wall"))

    def test_conversation_history_is_bounded_to_recent_turns(self) -> None:
        history = [{"role": "user", "content": f"Turn {i}"} for i in range(10)]
        trimmed = trim_conversation_history(history, max_turns=4)
        self.assertEqual(len(trimmed), 4)
        self.assertEqual(trimmed[0]["content"], "Turn 6")


if __name__ == "__main__":
    unittest.main()
