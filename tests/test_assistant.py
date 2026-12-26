"""Automated Round 2 QA tests for VidyaSetuAssistant (12 required scenarios + config)."""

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


class TestRound2HybridAssistant(unittest.TestCase):
    """Covers all 12 Round 2 QA scenarios."""

    def test_01_valid_english_question(self) -> None:
        mock_client = _MockGeminiClient(response_text="1. Which organelle produces energy in a cell?")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(
            question="Cell Structure",
            language="en",
            response_type="practice_questions",
            is_online=True,
        ).to_dict()

        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "gemini")
        self.assertEqual(res["language"], "en")
        self.assertEqual(res["response_type"], "practice_questions")
        self.assertTrue(res["is_generative"])
        self.assertIsNone(res["error"])
        self.assertIn("organelle", res["response"])

    def test_02_valid_telugu_question(self) -> None:
        mock_client = _MockGeminiClient(response_text="కిరణజన్య సంయోగక్రియ ద్వారా మొక్కలు ఆహారాన్ని తయారు చేస్తాయి.")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(
            question="కిరణజన్య సంయోగక్రియ అంటే ఏమిటి?",
            language="te",
            response_type="explanation",
            is_online=True,
        ).to_dict()

        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "gemini")
        self.assertEqual(res["language"], "te")
        self.assertEqual(res["response_type"], "explanation")
        self.assertTrue(res["is_generative"])
        self.assertIn("మొక్కలు", res["response"])

    def test_03_empty_question(self) -> None:
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=_MockGeminiClient("unused"))
        res = assistant.ask(question="   ", language="en").to_dict()

        self.assertFalse(res["success"])
        self.assertEqual(res["source"], "none")
        self.assertEqual(res["error"]["code"], "INVALID_INPUT")
        self.assertFalse(res["is_generative"])

    def test_04_missing_api_key(self) -> None:
        assistant = VidyaSetuAssistant(config=AIConfig(api_key=None), client=None)
        res = assistant.ask(question="What is quantum entanglement?", language="en", is_online=True).to_dict()

        self.assertFalse(res["success"])
        self.assertEqual(res["source"], "none")
        self.assertEqual(res["error"]["code"], "API_KEY_MISSING")
        self.assertTrue(res["error"]["offline_fallback"])
        self.assertFalse(res["is_generative"])

    def test_05_gemini_api_timeout(self) -> None:
        mock_client = _MockGeminiClient(exc=TimeoutError("Request timed out"))
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(question="Explain refraction of light", language="en", is_online=True).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "API_TIMEOUT")
        self.assertTrue(res["error"]["offline_fallback"])

    def test_06_invalid_api_response(self) -> None:
        mock_client = _MockGeminiClient(response_text="   ")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)

        res = assistant.ask(question="Explain reflection", language="en", is_online=True).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "UNEXPECTED_RESPONSE")
        self.assertFalse(res["is_generative"])

    def test_07_offline_mode_predefined_and_downloaded_lessons(self) -> None:
        spy_client = _MockGeminiClient(response_text="Must not call")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=spy_client)
        lessons = [
            {
                "id": "sci-8-metals",
                "title": "Metals and Non-Metals",
                "title_te": "లోహాలు మరియు అలోహాలు",
                "summary": "Properties of metals such as malleability.",
                "content": {
                    "sections": [
                        {
                            "heading_en": "Malleability",
                            "heading_te": "సంఘాతవర్ధనీయత",
                            "body_en": "Metals can be beaten into thin sheets. This is called malleability.",
                            "body_te": "లోహాలను పలుచని రేకులుగా కొట్టగల ధర్మాన్ని సంఘాతవర్ధనీయత అంటారు.",
                        }
                    ]
                },
            }
        ]

        res_lesson = assistant.ask(
            question="What is malleability?",
            language="en",
            response_type="explanation",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()
        self.assertTrue(res_lesson["success"])
        self.assertEqual(res_lesson["source"], "local_content")
        self.assertFalse(res_lesson["is_generative"])
        self.assertIn("thin sheets", res_lesson["response"])

        res_predefined = assistant.ask(
            question="Explain photosynthesis",
            language="te",
            response_type="explanation",
            is_online=False,
        ).to_dict()
        self.assertTrue(res_predefined["success"])
        self.assertEqual(res_predefined["source"], "local_content")
        self.assertFalse(res_predefined["is_generative"])

    def test_08_cached_response_retrieval(self) -> None:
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
            self.assertEqual(online_res["source"], "gemini")
            self.assertTrue(online_res["is_generative"])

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
            self.assertIn("longitudinal waves", offline_res["response"])

    def test_09_unknown_offline_question(self) -> None:
        spy_client = _MockGeminiClient(response_text="Must not call")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=spy_client)

        res = assistant.ask(
            question="Explain black holes in detail",
            language="en",
            response_type="explanation",
            is_online=False,
        ).to_dict()

        self.assertFalse(res["success"])
        self.assertEqual(res["source"], "none")
        self.assertTrue(res["requires_internet"])
        self.assertFalse(res["is_generative"])
        self.assertEqual(res["error"]["code"], "OFFLINE_INTERNET_REQUIRED")

    def test_10_language_selection(self) -> None:
        for lang in ("te", "en", "bilingual"):
            mock_client = _MockGeminiClient(response_text=f"Sample {lang} explanation")
            assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=mock_client)
            res = assistant.ask(question="What is force?", language=lang, is_online=True).to_dict()
            self.assertTrue(res["success"])
            self.assertEqual(res["language"], lang)

        bad_res = VidyaSetuAssistant(config=AIConfig(api_key="valid-key")).ask(
            question="What is force?",
            language="es",
        ).to_dict()
        self.assertFalse(bad_res["success"])
        self.assertEqual(bad_res["error"]["code"], "INVALID_INPUT")

    def test_11_api_failure_falls_back_to_local_content(self) -> None:
        failing_client = _MockGeminiClient(exc=ConnectionError("Network is unreachable"))
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=failing_client)

        res = assistant.ask(
            question="Explain friction",
            language="en",
            response_type="explanation",
            is_online=True,
        ).to_dict()

        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "local_content")
        self.assertFalse(res["is_generative"])
        self.assertIn("Friction", res["response"])

    def test_12_no_accidental_api_call_in_offline_mode(self) -> None:
        spy_client = _MockGeminiClient(response_text="Should never be called")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=spy_client)

        assistant.ask(question="Explain photosynthesis", language="te", is_online=False)
        assistant.ask(question="Generate quiz on Coal", response_type="practice_questions", is_online=False)
        assistant.ask(question="Unknown topic", language="en", is_online=False)

        self.assertEqual(spy_client.models.call_count, 0)


if __name__ == "__main__":
    unittest.main()
