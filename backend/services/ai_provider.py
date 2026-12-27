"""AI Assistant provider interface and resilience primitives."""

from abc import ABC, abstractmethod
from pathlib import Path
import sys
import threading
import time


def _ensure_repo_root_on_path():
    """Ensure the repository root (parent of backend/ and ai/) is on sys.path."""
    repo_root = str(Path(__file__).resolve().parent.parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)


class AssistantProvider(ABC):
    """Abstract interface that any AI assistant provider must implement."""

    @property
    @abstractmethod
    def provider_name(self):
        """Return a short identifier for the provider (e.g., 'gemini')."""

    @abstractmethod
    def generate_answer(
        self, question, language, lesson_context=None, subject_context=None
    ):
        """Generate an answer dict with keys: answer, language, source."""


class VidyaSetuAIProvider(AssistantProvider):
    """Adapter bridging ai.assistant.VidyaSetuAssistant to AssistantProvider."""

    def __init__(self, assistant=None):
        if assistant is None:
            _ensure_repo_root_on_path()
            from ai.assistant import VidyaSetuAssistant

            assistant = VidyaSetuAssistant()
        self._assistant = assistant

    @property
    def provider_name(self):
        return "vidyasetu-ai"

    def generate_answer(
        self, question, language, lesson_context=None, subject_context=None
    ):
        context_str = None
        lesson_id = None
        chapter = None
        subject = subject_context

        if isinstance(lesson_context, dict):
            if lesson_context.get("id") is not None:
                lesson_id = str(lesson_context["id"])
            if not subject and lesson_context.get("subject"):
                subject = str(lesson_context["subject"])
            chapter = lesson_context.get("title")
            parts = [
                f"Title: {lesson_context.get('title')}"
                if lesson_context.get("title")
                else None,
                f"Telugu Title: {lesson_context.get('telugu_title')}"
                if lesson_context.get("telugu_title")
                else None,
                f"Subject: {lesson_context.get('subject')}"
                if lesson_context.get("subject")
                else None,
                f"Summary: {lesson_context.get('summary')}"
                if lesson_context.get("summary")
                else None,
            ]
            context_str = "\n".join(p for p in parts if p) or None
        elif isinstance(lesson_context, str):
            context_str = lesson_context

        is_online = self._assistant.config.is_configured()
        resp = self._assistant.ask(
            question=question,
            language=language or "bilingual",
            lesson_context=context_str,
            is_online=is_online,
            subject=subject,
            chapter=chapter,
            lesson_id=lesson_id,
        )
        if resp.success and resp.response and resp.response.strip():
            return {
                "answer": resp.response.strip(),
                "language": resp.language,
                "source": resp.source,
            }
        if (
            resp.error
            and isinstance(resp.error.get("message"), str)
            and resp.error["message"].strip()
        ):
            return {
                "answer": resp.error["message"].strip(),
                "language": resp.language,
                "source": resp.source or self.provider_name,
            }
        raise RuntimeError("AI assistant returned an empty response")


def create_default_assistant_provider():
    """Instantiate VidyaSetuAIProvider, returning None if ai package is unavailable."""
    try:
        return VidyaSetuAIProvider()
    except Exception:
        return None


class CircuitBreaker:
    """Lightweight thread-safe circuit breaker for AI provider calls."""

    def __init__(self):
        self._lock = threading.Lock()
        self._consecutive_failures = 0
        self._opened_until = 0.0

    def is_open(self):
        with self._lock:
            if self._opened_until <= 0.0:
                return False
            if time.monotonic() >= self._opened_until:
                # Half-open transition: allow next probe and reset window
                self._opened_until = 0.0
                self._consecutive_failures = 0
                return False
            return True

    def record_success(self):
        with self._lock:
            self._consecutive_failures = 0
            self._opened_until = 0.0

    def record_failure(self, threshold=3, cooldown_seconds=30.0):
        with self._lock:
            self._consecutive_failures += 1
            if self._consecutive_failures >= threshold:
                self._opened_until = time.monotonic() + cooldown_seconds

    def reset(self):
        with self._lock:
            self._consecutive_failures = 0
            self._opened_until = 0.0


_active_provider = None
ai_circuit_breaker = CircuitBreaker()


def register_assistant_provider(provider):
    """Register an AssistantProvider instance for /api/assistant."""
    global _active_provider
    if provider is not None and not isinstance(provider, AssistantProvider):
        raise TypeError("provider must implement AssistantProvider")
    _active_provider = provider
    ai_circuit_breaker.reset()


def get_assistant_provider():
    """Return the currently registered AssistantProvider, or None if unavailable."""
    return _active_provider


def clear_assistant_provider():
    """Reset the registered AssistantProvider and circuit breaker."""
    global _active_provider
    _active_provider = None
    ai_circuit_breaker.reset()
