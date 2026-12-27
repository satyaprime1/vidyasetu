"""Reusable Groq provider service wrapper with offline guard and selective transient retry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.config import AIConfig, get_ai_config
from ai.response_handler import classify_gemini_exception

TRANSIENT_ERROR_CODES = {"API_TIMEOUT", "NETWORK_ERROR"}


@dataclass(frozen=True)
class GroqResult:
    """Internal result from a GroqService generation call."""

    ok: bool
    text: str = ""
    error_code: str | None = None
    error_message: str | None = None
    attempts: int = 1
    provider: str = "groq"


class GroqService:
    """Encapsulates Groq SDK calls, offline safety, timeouts, and error handling."""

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
            from groq import Groq  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("GROQ_SDK_NOT_INSTALLED") from exc

        self._client = Groq(
            api_key=self.config.groq_api_key,
            timeout=self.config.timeout_seconds,
        )
        return self._client

    def generate(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        offline_mode: bool = False,
    ) -> GroqResult:
        """Send a prompt to Groq when online, retrying only transient timeout/network failures."""
        if offline_mode:
            return GroqResult(
                ok=False,
                error_code="OFFLINE_MODE",
                error_message="Groq online provider is disabled in offline mode.",
                attempts=0,
            )

        if self._client is None and not self.config.is_groq_configured():
            return GroqResult(
                ok=False,
                error_code="API_KEY_MISSING",
                error_message="Groq provider is unavailable because GROQ_API_KEY is not configured.",
                attempts=0,
            )

        try:
            client = self._get_client()
        except RuntimeError as exc:
            if str(exc) == "GROQ_SDK_NOT_INSTALLED":
                return GroqResult(
                    ok=False,
                    error_code="SDK_NOT_INSTALLED",
                    error_message="The 'groq' package is not installed in this environment.",
                    attempts=0,
                )
            raise

        total_attempts = 1 + self.max_retries
        last_code = "API_ERROR"
        last_message = "The Groq AI service could not process this request right now."

        for attempt in range(1, total_attempts + 1):
            try:
                raw_response = client.chat.completions.create(
                    model=self.config.groq_model_name,
                    messages=[
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=self.config.temperature,
                    max_tokens=self.config.max_output_tokens,
                )
            except Exception as exc:
                last_code, last_message = classify_gemini_exception(exc)
                if last_code in TRANSIENT_ERROR_CODES and attempt < total_attempts:
                    continue
                return GroqResult(
                    ok=False,
                    error_code=last_code,
                    error_message=last_message,
                    attempts=attempt,
                )

            choices = getattr(raw_response, "choices", None) or []
            msg = getattr(choices[0], "message", None) if choices else None
            content = getattr(msg, "content", None)
            if not isinstance(content, str) or not content.strip():
                return GroqResult(
                    ok=False,
                    error_code="UNEXPECTED_RESPONSE",
                    error_message="The Groq service returned an empty or invalid response.",
                    attempts=attempt,
                )

            return GroqResult(ok=True, text=content.strip(), attempts=attempt)

        return GroqResult(
            ok=False,
            error_code=last_code,
            error_message=last_message,
            attempts=total_attempts,
        )
