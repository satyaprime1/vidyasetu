"""Unit tests for VidyaSetuAssistant hybrid online, offline, and cache modes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ai.assistant import VidyaSetuAssistant
from ai.cache import AIResponseCache
from ai.config import AIConfig


class _MockModels:
    def __init__(self, response_text: str | None = None, exc: Exception | None = None) -> None:
        self.response_text = response_text
        self.exc = exc
        self.call_count = 0

    def generate_content(self, *, model: str, contents: str, config: dict):
        self.call_count += 1
        if self.exc is not None:
            raise self.exc
        return SimpleNamespace(text=self.response_text)


class _MockGeminiClient:
    def __init__(self, response_text: str | None = None, exc: Exception | None = None) -> None:
        self.models = _MockModels(response_text=response_text, exc=exc)


class TestAIConfig(unittest.TestCase):
    """Verify environment configuration and secret safety."""

    def test_placeholder_key_is_not_configured(self) -> None:
        cfg = AIConfig(api_key="your_api_key_here")
        self.assertFalse(cfg.is_configured())

    def test_safe_summary_never_exposes_api_key(self) -> None:
        secret = "AIzaSyTestSecretKey12345"
        cfg = AIConfig(api_key=secret)
        self.assertTrue(cfg.is_configured())
        summary = cfg.safe_summary()
        self.assertNotIn(secret, str(summary))
        self.assertTrue(summary["configured"])


class TestVidyaSetuAssistantOnlineAndErrors(unittest.TestCase):
    """Verify online Gemini behavior, response schema, and error classification."""

    def test_telugu_question_handling(self) -> None:
        mock_client = _MockGeminiClient(response_text="కిరణజన్య సంయోగక్రియ ద్వారా మొక్కలు ఆహారాన్ని తయారు చేస్తాయి.")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(
            question="కిరణజన్య సంయోగక్రియ అంటే ఏమిటి?",
            language="te",
            response_type="concept_explanation",
            is_online=True,
        ).to_dict()

        self.assertTrue(res["success"])
        self.assertEqual(res["language"], "te")
        self.assertEqual(res["response_type"], "concept_explanation")
        self.assertEqual(res["source"], "gemini_live")
        self.assertTrue(res["is_generative"])
        self.assertFalse(res["requires_internet"])
        self.assertIsNone(res["error"])
        self.assertIn("మొక్కలు", res["response_text"])

    def test_english_practice_question_generation(self) -> None:
        mock_client = _MockGeminiClient(response_text="1. Which organelle is the powerhouse of the cell?")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(
            question="Cell Structure",
            language="en",
            response_type="practice_questions",
            is_online=True,
        ).to_dict()

        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "gemini_live")
        self.assertTrue(res["is_generative"])
        self.assertIn("organelle", res["response_text"])

    def test_empty_question_returns_invalid_input(self) -> None:
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=_MockGeminiClient("unused"))
        res = assistant.ask(question="   ", language="en").to_dict()

        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "INVALID_INPUT")
        self.assertFalse(res["is_generative"])

    def test_missing_api_key_without_local_match_returns_api_key_missing(self) -> None:
        assistant = VidyaSetuAssistant(config=AIConfig(api_key=None), client=None)
        res = assistant.ask(question="What is quantum entanglement?", language="en", is_online=True).to_dict()

        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "API_KEY_MISSING")
        self.assertTrue(res["error"]["offline_fallback"])
        self.assertFalse(res["is_generative"])

    def test_invalid_api_key_error_is_classified(self) -> None:
        mock_client = _MockGeminiClient(exc=RuntimeError("401 Unauthorized: API key not valid"))
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="bad-key"), client=mock_client)

        res = assistant.ask(question="Explain Ohm's law?", language="en", is_online=True).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "INVALID_API_KEY")
        self.assertNotIn("bad-key", str(res))

    def test_api_timeout_error_is_classified(self) -> None:
        mock_client = _MockGeminiClient(exc=TimeoutError("Request timed out"))
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(question="Explain refraction of light", language="en", is_online=True).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "API_TIMEOUT")
        self.assertTrue(res["error"]["offline_fallback"])

    def test_network_disconnection_error_is_classified(self) -> None:
        mock_client = _MockGeminiClient(exc=ConnectionError("Network is unreachable"))
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(question="Explain electromagnetic induction", language="en", is_online=True).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "NETWORK_ERROR")
        self.assertTrue(res["error"]["offline_fallback"])

    def test_unexpected_empty_response_is_handled(self) -> None:
        mock_client = _MockGeminiClient(response_text="   ")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(question="Explain reflection", language="en", is_online=True).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "UNEXPECTED_RESPONSE")


class TestHybridOfflineAndCache(unittest.TestCase):
    """Verify offline-first behavior, local caching, and non-generative labeling."""

    def test_offline_mode_never_calls_gemini_and_uses_predefined(self) -> None:
        spy_client = _MockGeminiClient(response_text="Should never be called")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=spy_client)

        res = assistant.ask(
            question="Explain photosynthesis",
            language="te",
            response_type="concept_explanation",
            is_online=False,
        ).to_dict()

        self.assertEqual(spy_client.models.call_count, 0)
        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "predefined_offline")
        self.assertFalse(res["is_generative"])
        self.assertFalse(res["requires_internet"])

    def test_online_response_is_cached_and_reused_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_file = Path(tmpdir) / "ai_cache.json"
            mock_client = _MockGeminiClient(response_text="Sound travels as longitudinal waves in air.")

            online_assistant = VidyaSetuAssistant(
                config=AIConfig(api_key="valid-key"),
                client=mock_client,
                cache=AIResponseCache(cache_file),
            )
            online_res = online_assistant.ask(
                question="How does sound travel?",
                language="en",
                response_type="doubt_clarification",
                is_online=True,
            ).to_dict()
            self.assertEqual(online_res["source"], "gemini_live")
            self.assertTrue(online_res["is_generative"])

            # Simulate app restart while offline with a spy client that must not be called.
            spy_client = _MockGeminiClient(response_text="Must not call")
            offline_assistant = VidyaSetuAssistant(
                config=AIConfig(api_key=None),
                client=spy_client,
                cache=AIResponseCache(cache_file),
            )
            offline_res = offline_assistant.ask(
                question="  how does   sound travel? ",
                language="en",
                response_type="doubt_clarification",
                is_online=False,
            ).to_dict()

            self.assertEqual(spy_client.models.call_count, 0)
            self.assertTrue(offline_res["success"])
            self.assertEqual(offline_res["source"], "local_cache")
            self.assertFalse(offline_res["is_generative"])
            self.assertIn("longitudinal waves", offline_res["response_text"])

    def test_offline_searches_downloaded_lessons(self) -> None:
        spy_client = _MockGeminiClient(response_text="Must not call")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=spy_client)
        lessons = [
            {
                "id": "sci-8-metals",
                "title": "Metals and Non-Metals",
                "title_te": "లోహాలు మరియు అలోహాలు",
                "summary": "Properties of metals such as malleability and ductility.",
                "content": {
                    "sections": [
                        {
                            "heading_en": "Malleability",
                            "heading_te": "సంఘాతవర్ధనీయత",
                            "body_en": "Metals can be beaten into thin sheets. This property is called malleability.",
                            "body_te": "లోహాలను పలుచని రేకులుగా కొట్టగల ధర్మాన్ని సంఘాతవర్ధనీయత అంటారు.",
                        }
                    ]
                },
            }
        ]

        res = assistant.ask(
            question="What is malleability?",
            language="en",
            response_type="concept_explanation",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()

        self.assertEqual(spy_client.models.call_count, 0)
        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "downloaded_lesson")
        self.assertFalse(res["is_generative"])
        self.assertIn("thin sheets", res["response_text"])

    def test_offline_uncached_dynamic_request_requires_internet(self) -> None:
        spy_client = _MockGeminiClient(response_text="Must not call")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=spy_client)

        res = assistant.ask(
            question="Generate new questions on Coal and Petroleum",
            language="en",
            response_type="practice_questions",
            is_online=False,
        ).to_dict()

        self.assertEqual(spy_client.models.call_count, 0)
        self.assertFalse(res["success"])
        self.assertTrue(res["requires_internet"])
        self.assertFalse(res["is_generative"])
        self.assertEqual(res["error"]["code"], "OFFLINE_INTERNET_REQUIRED")


if __name__ == "__main__":
    unittest.main()
