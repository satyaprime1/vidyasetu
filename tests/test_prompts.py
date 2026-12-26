"""Unit tests for VidyaSetu educational prompt templates."""

from __future__ import annotations

import unittest

from ai.prompts import PROMPT_TYPES, SUPPORTED_LANGUAGES, build_prompt, normalize_prompt_type


class TestPromptTemplates(unittest.TestCase):
    """Verify prompt construction, language support, step-by-step solving, and validation."""

    def test_all_prompt_types_build_successfully(self) -> None:
        for prompt_type in PROMPT_TYPES:
            with self.subTest(prompt_type=prompt_type):
                system_inst, user_prompt = build_prompt(
                    prompt_type=prompt_type,
                    question="What is photosynthesis?",
                    language="en",
                )
                self.assertIn("Class 8", system_inst)
                self.assertIn("Do NOT invent", system_inst)
                self.assertIn("What is photosynthesis?", user_prompt)

    def test_concept_explanation_alias_normalizes_to_explanation(self) -> None:
        self.assertEqual(normalize_prompt_type("concept_explanation"), "explanation")
        _, user_prompt = build_prompt(
            prompt_type="concept_explanation",
            question="What is force?",
            language="en",
        )
        self.assertIn("What is force?", user_prompt)

    def test_telugu_and_bilingual_language_instructions(self) -> None:
        for lang in SUPPORTED_LANGUAGES:
            with self.subTest(language=lang):
                system_inst, _ = build_prompt(
                    prompt_type="doubt_clarification",
                    question="కణం అంటే ఏమిటి?",
                    language=lang,
                )
                self.assertIn("Language Instruction:", system_inst)

    def test_step_by_step_problem_solving_prompt(self) -> None:
        _, user_prompt = build_prompt(
            prompt_type="step_by_step",
            question="If a force of 20 N acts on an area of 4 m^2, find pressure.",
            language="en",
        )
        self.assertIn("step by step", user_prompt.lower())

    def test_includes_lesson_and_extra_context_when_provided(self) -> None:
        _, user_prompt = build_prompt(
            prompt_type="quiz_feedback",
            question="Why is mitochondria called the powerhouse?",
            language="te",
            lesson_context="Chapter 2: Cell Structure",
            extra_context="Student selected option A.",
        )
        self.assertIn("Lesson Context:\nChapter 2: Cell Structure", user_prompt)
        self.assertIn("Additional Context:\nStudent selected option A.", user_prompt)

    def test_rejects_empty_question(self) -> None:
        with self.assertRaises(ValueError):
            build_prompt(prompt_type="explanation", question="   ", language="te")

    def test_rejects_unsupported_prompt_type(self) -> None:
        with self.assertRaises(ValueError):
            build_prompt(prompt_type="unknown_type", question="What is force?", language="en")

    def test_rejects_unsupported_language(self) -> None:
        with self.assertRaises(ValueError):
            build_prompt(prompt_type="explanation", question="What is force?", language="fr")


if __name__ == "__main__":
    unittest.main()
