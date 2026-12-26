"""AI Assistant provider interface for Sai Harshini's Gemini integration."""

from abc import ABC, abstractmethod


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


_active_provider = None


def register_assistant_provider(provider):
    """Register an AssistantProvider instance for /api/assistant."""
    global _active_provider
    if provider is not None and not isinstance(provider, AssistantProvider):
        raise TypeError("provider must implement AssistantProvider")
    _active_provider = provider


def get_assistant_provider():
    """Return the currently registered AssistantProvider, or None if unavailable."""
    return _active_provider


def clear_assistant_provider():
    """Reset the registered AssistantProvider (useful for testing)."""
    global _active_provider
    _active_provider = None
