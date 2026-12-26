"""Integration tests for Flask/Frontend AI contract, context caching, and transient retries."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ai.assistant import VidyaSetuAssistant, ask_assistant
from ai.cache_manager import AIResponseCache
from ai.config import AIConfig
from ai.gemini_service import GeminiService


class _FlakyModels:
    def __init__(self, succeed_on_attempt: int, text: str) -> None:
        self.attempt = 0
        self.succeed_on_attempt = succeed_on_attempt
        self.text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        self.attempt += 1
        if self.attempt < self.succeed_on_attempt:
            raise TimeoutError("Transient timeout")
        return SimpleNamespace(text=self.text)


class _FlakyClient:
    def __init__(self, succeed_on_attempt: int, text: str) -> None:
        self.models = _FlakyModels(succeed_on_attempt=succeed_on_attempt, text=text)


class TestIntegrationContract(unittest.TestCase):
    """Verify Flask/Frontend contract, context-aware caching, and retry behavior."""

    def test_transient_timeout_retries_once_and_succeeds(self) -> None:
        client = _FlakyClient(succeed_on_attempt=2, text="Recovered explanation")
        service = GeminiService(config=AIConfig(api_key="valid-key"), client=client, max_retries=1)
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertTrue(res.ok)
        self.assertEqual(res.attempts, 2)
        self.assertEqual(res.text, "Recovered explanation")

    def test_flask_contract_with_lesson_context_and_json_serializable(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AIResponseCache(Path(tmpdir) / "cache.json")
            client = _FlakyClient(succeed_on_attempt=1, text="Photosynthesis uses sunlight and chlorophyll.")
            assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client, cache=cache)

            res = assistant.ask(
                question="Explain photosynthesis",
                language="en",
                response_type="explanation",
                class_level=8,
                subject="Science",
                lesson_id="BIO001",
                lesson_content="Photosynthesis occurs in green leaves using chlorophyll.",
                is_online=True,
            ).to_dict()

            serialized = json.dumps(res)
            self.assertIn("Photosynthesis", serialized)
            self.assertTrue(res["success"])
            self.assertEqual(res["source"], "gemini")
            self.assertEqual(res["context_mode"], "lesson_based")

            # Materially different lesson_id must NOT reuse BIO001's cached answer offline
            other_lesson = assistant.ask(
                question="Explain photosynthesis",
                language="en",
                response_type="explanation",
                class_level=8,
                subject="Science",
                lesson_id="BIO999",
                lesson_content="Different chapter about metals.",
                is_online=False,
            ).to_dict()
            self.assertNotEqual(other_lesson["source"], "local_cache")

    def test_malformed_quiz_json_is_rejected_safely(self) -> None:
        client = _FlakyClient(succeed_on_attempt=1, text="[ { broken json")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client)
        res = assistant.ask(
            question="Generate quiz on Cell",
            language="en",
            response_type="practice_questions",
            is_online=True,
        ).to_dict()
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "UNEXPECTED_RESPONSE")

    def test_invalid_class_level_returns_invalid_input(self) -> None:
        res = ask_assistant(question="What is force?", language="en", class_level=99)
        self.assertFalse(res["success"])
        self.assertEqual(res["error"]["code"], "INVALID_INPUT")

    def test_repeated_online_question_hits_cache_without_duplicate_api_call(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AIResponseCache(Path(tmpdir) / "cache.json")
            client = _FlakyClient(succeed_on_attempt=1, text="Force is a push or pull.")
            assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client, cache=cache)

            first = assistant.ask(question="What is force?", language="en", subject="Science", is_online=True).to_dict()
            second = assistant.ask(question="  what is   force? ", language="en", subject="Science", is_online=True).to_dict()

            self.assertEqual(first["source"], "gemini")
            self.assertEqual(second["source"], "local_cache")
            self.assertFalse(second["is_generative"])
            self.assertEqual(client.models.attempt, 1)

    def test_structured_explanation_json_validated_and_attached(self) -> None:
        payload = json.dumps(
            {
                "topic": "Photosynthesis",
                "simple_explanation": "Plants make food using sunlight.",
                "real_life_example": "Green leaves in sunlight.",
                "key_points": ["Uses chlorophyll", "Releases oxygen"],
                "summary": "Sunlight powers plant food production.",
            }
        )
        client = _FlakyClient(succeed_on_attempt=1, text=payload)
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client)

        res = assistant.ask(question="Explain photosynthesis", language="en", response_type="explanation", is_online=True).to_dict()
        self.assertTrue(res["success"])
        self.assertEqual(res["structured_data"]["topic"], "Photosynthesis")


if __name__ == "__main__":
    unittest.main()
