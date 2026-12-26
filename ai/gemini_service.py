"""Reusable Google GenAI SDK service wrapper with selective transient retry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.config import AIConfig, get_ai_config
from ai.response_handler import classify_gemini_exception

TRANSIENT_ERROR_CODES = {"API_TIMEOUT", "NETWORK_ERROR"}


@dataclass(frozen=True)
class GeminiResult:
    """Internal result from a GeminiService generation call."""

    ok: bool
    text: str = ""
    error_code: str | None = None
    error_message: str | None = None
    attempts: int = 1


class GeminiService:
    """Encapsulates Google GenAI SDK calls, model config, timeouts, and error handling."""

    def __init__(
        self,
        config: AIConfig | None = None,
        client: Any | None = None,
        max_retries: int = 1,
    ) -> None:
        self.config = config or get_ai_config()
        self._client = client
        self.max_retries = max(0, int(max_retries))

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
        """Send a prompt to Gemini, retrying only transient timeout/network failures."""

        if self._client is None and not self.config.is_configured():
            return GeminiResult(
                ok=False,
                error_code="API_KEY_MISSING",
                error_message="AI assistant is unavailable because GEMINI_API_KEY is not configured.",
                attempts=0,
            )

        try:
            client = self._get_client()
        except RuntimeError as exc:
            if str(exc) == "SDK_NOT_INSTALLED":
                return GeminiResult(
                    ok=False,
                    error_code="SDK_NOT_INSTALLED",
                    error_message="The 'google-genai' package is not installed in this environment.",
                    attempts=0,
                )
            raise

        total_attempts = 1 + self.max_retries
        last_code = "API_ERROR"
        last_message = "The AI service could not process this request right now."

        for attempt in range(1, total_attempts + 1):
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
                last_code, last_message = classify_gemini_exception(exc)
                if last_code in TRANSIENT_ERROR_CODES and attempt < total_attempts:
                    continue
                return GeminiResult(
                    ok=False,
                    error_code=last_code,
                    error_message=last_message,
                    attempts=attempt,
                )

            response_text = getattr(raw_response, "text", None)
            if not isinstance(response_text, str) or not response_text.strip():
                return GeminiResult(
                    ok=False,
                    error_code="UNEXPECTED_RESPONSE",
                    error_message="The AI service returned an empty or invalid response.",
                    attempts=attempt,
                )

            return GeminiResult(ok=True, text=response_text.strip(), attempts=attempt)

        return GeminiResult(
            ok=False,
            error_code=last_code,
            error_message=last_message,
            attempts=total_attempts,
        )
