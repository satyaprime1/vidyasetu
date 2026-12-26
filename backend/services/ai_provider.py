"""AI Assistant provider interface and resilience primitives."""

from abc import ABC, abstractmethod
import threading
import time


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
