"""Unit tests for bilingual Telugu/English detection and language resolution."""

from __future__ import annotations

import unittest

from ai.language_handler import (
    check_output_language_consistency,
    detect_language,
    resolve_language,
)


class TestLanguageHandler(unittest.TestCase):
    """Verify Telugu, English, mixed-script, and mismatch detection."""

    def test_detects_telugu_and_english(self) -> None:
        self.assertEqual(detect_language("కణం అంటే ఏమిటి?"), "te")
        self.assertEqual(detect_language("What is a cell?"), "en")

    def test_detects_mixed_language_input(self) -> None:
        mixed = "కణం అంటే what is cell structure in plants?"
        self.assertEqual(detect_language(mixed), "mixed")
        res = resolve_language(mixed, preferred_language="auto")
        self.assertTrue(res.is_mixed_input)
        self.assertEqual(res.output_language, "bilingual")

    def test_explicit_language_selection_and_mismatch_flag(self) -> None:
        res = resolve_language("What is photosynthesis?", preferred_language="te")
        self.assertEqual(res.output_language, "te")
        self.assertEqual(res.detected_input_language, "en")
        self.assertTrue(res.language_mismatch)

    def test_rejects_unsupported_language(self) -> None:
        with self.assertRaises(ValueError):
            resolve_language("Hello", preferred_language="fr")

    def test_output_language_consistency_checks(self) -> None:
        self.assertTrue(check_output_language_consistency("కణం జీవుల ప్రమాణం", "te")[0])
        self.assertFalse(check_output_language_consistency("Only English text", "te")[0])
        self.assertTrue(check_output_language_consistency("కణం (Cell) is the basic unit", "bilingual")[0])


if __name__ == "__main__":
    unittest.main()
