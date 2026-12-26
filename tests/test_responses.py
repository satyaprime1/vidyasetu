"""Unit tests for response_handler formatting and exception classification."""

from __future__ import annotations

import unittest

from ai.response_handler import (
    build_error_response,
    build_success_response,
    classify_gemini_exception,
)


class TestResponseHandler(unittest.TestCase):
    """Verify standardized JSON payload and honest generative attribution."""

    def test_success_response_marks_is_generative_only_for_gemini(self) -> None:
        live = build_success_response(
            source="gemini",
            language="te",
            response_type="explanation",
            response="తెలుగు వివరణ",
            model="gemini-2.5-flash",
        ).to_dict()
        local = build_success_response(
            source="local_cache",
            language="te",
            response_type="explanation",
            response="తెలుగు వివరణ",
            model="offline-cache",
        ).to_dict()

        self.assertTrue(live["is_generative"])
        self.assertFalse(local["is_generative"])
        self.assertEqual(live["source"], "gemini")
        self.assertEqual(local["source"], "local_cache")

    def test_error_response_structure(self) -> None:
        err = build_error_response(
            code="OFFLINE_INTERNET_REQUIRED",
            message="Internet required.",
            language="en",
            response_type="practice_questions",
            model="offline-local",
            offline_fallback=True,
            requires_internet=True,
        ).to_dict()

        self.assertFalse(err["success"])
        self.assertEqual(err["source"], "none")
        self.assertFalse(err["is_generative"])
        self.assertTrue(err["requires_internet"])
        self.assertEqual(err["error"]["code"], "OFFLINE_INTERNET_REQUIRED")

    def test_classify_gemini_exception_cases(self) -> None:
        self.assertEqual(classify_gemini_exception(TimeoutError("timed out"))[0], "API_TIMEOUT")
        self.assertEqual(classify_gemini_exception(RuntimeError("429 quota exceeded"))[0], "QUOTA_EXCEEDED")
        self.assertEqual(classify_gemini_exception(ConnectionError("network down"))[0], "NETWORK_ERROR")
        self.assertEqual(classify_gemini_exception(RuntimeError("401 invalid api key"))[0], "INVALID_API_KEY")
        self.assertEqual(classify_gemini_exception(ValueError("unknown"))[0], "API_ERROR")


if __name__ == "__main__":
    unittest.main()
