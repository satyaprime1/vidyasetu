"""Unit tests for GeminiService (mocked SDK responses and failure handling)."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from ai.config import AIConfig
from ai.gemini_service import GeminiService


class _FakeModels:
    def __init__(self, text: str | None = None, exc: Exception | None = None) -> None:
        self.text = text
        self.exc = exc
        self.calls: list[dict] = []

    def generate_content(self, *, model: str, contents: str, config: dict):
        self.calls.append({"model": model, "contents": contents, "config": config})
        if self.exc is not None:
            raise self.exc
        return SimpleNamespace(text=self.text)


class _FakeClient:
    def __init__(self, text: str | None = None, exc: Exception | None = None) -> None:
        self.models = _FakeModels(text=text, exc=exc)


class TestGeminiService(unittest.TestCase):
    """Verify GeminiService model configuration, errors, and output."""

    def test_missing_api_key_returns_api_key_missing(self) -> None:
        service = GeminiService(config=AIConfig(api_key=None), client=None)
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "API_KEY_MISSING")

    def test_quota_exceeded_error_is_classified(self) -> None:
        client = _FakeClient(exc=RuntimeError("429 RESOURCE_EXHAUSTED: Quota exceeded"))
        service = GeminiService(config=AIConfig(api_key="valid"), client=client)
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "QUOTA_EXCEEDED")

    def test_timeout_error_is_classified(self) -> None:
        client = _FakeClient(exc=TimeoutError("Timed out"))
        service = GeminiService(config=AIConfig(api_key="valid"), client=client)
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "API_TIMEOUT")

    def test_network_error_is_classified(self) -> None:
        client = _FakeClient(exc=ConnectionError("Network unreachable"))
        service = GeminiService(config=AIConfig(api_key="valid"), client=client)
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "NETWORK_ERROR")

    def test_invalid_empty_response_is_classified(self) -> None:
        client = _FakeClient(text="   ")
        service = GeminiService(config=AIConfig(api_key="valid"), client=client)
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "UNEXPECTED_RESPONSE")

    def test_successful_generation_uses_configured_model(self) -> None:
        client = _FakeClient(text="  Clear Class 8 explanation  ")
        service = GeminiService(
            config=AIConfig(api_key="valid", model_name="gemini-2.5-flash"),
            client=client,
        )
        res = service.generate(system_instruction="sys", user_prompt="prompt")
        self.assertTrue(res.ok)
        self.assertEqual(res.text, "Clear Class 8 explanation")
        self.assertEqual(client.models.calls[0]["model"], "gemini-2.5-flash")


if __name__ == "__main__":
    unittest.main()
