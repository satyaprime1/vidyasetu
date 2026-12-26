"""Reusable Google GenAI SDK service wrapper for VidyaSetu."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.config import AIConfig, get_ai_config
from ai.response_handler import classify_gemini_exception


@dataclass(frozen=True)
class GeminiResult:
    """Internal result from a GeminiService generation call."""

    ok: bool
    text: str = ""
    error_code: str | None = None
    error_message: str | None = None


class GeminiService:
    """Encapsulates Google GenAI SDK calls, model config, timeouts, and error handling."""

    def __init__(self, config: AIConfig | None = None, client: Any | None = None) -> None:
        self.config = config or get_ai_config()
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client

        try:
            from google import genai  # type: ignore[import-not-found]
            from google.genai import types  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("SDK_NOT_INSTALLED") from exc

        timeout_ms = max(1000, int(self.config.timeout_seconds * 1000))
        self._client = genai.Client(
            api_key=self.config.api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )
        return self._client

    def generate(self, *, system_instruction: str, user_prompt: str) -> GeminiResult:
        """Send a prompt to Gemini and return a normalized GeminiResult."""

        if self._client is None and not self.config.is_configured():
            return GeminiResult(
                ok=False,
                error_code="API_KEY_MISSING",
                error_message="AI assistant is unavailable because GEMINI_API_KEY is not configured.",
            )

        try:
            client = self._get_client()
        except RuntimeError as exc:
            if str(exc) == "SDK_NOT_INSTALLED":
                return GeminiResult(
                    ok=False,
                    error_code="SDK_NOT_INSTALLED",
                    error_message="The 'google-genai' package is not installed in this environment.",
                )
            raise

        try:
            raw_response = client.models.generate_content(
                model=self.config.model_name,
                contents=user_prompt,
                config={
                    "system_instruction": system_instruction,
                    "temperature": self.config.temperature,
                    "max_output_tokens": self.config.max_output_tokens,
                },
            )
        except Exception as exc:
            code, message = classify_gemini_exception(exc)
            return GeminiResult(ok=False, error_code=code, error_message=message)

        response_text = getattr(raw_response, "text", None)
        if not isinstance(response_text, str) or not response_text.strip():
            return GeminiResult(
                ok=False,
                error_code="UNEXPECTED_RESPONSE",
                error_message="The AI service returned an empty or invalid response.",
            )

        return GeminiResult(ok=True, text=response_text.strip())
