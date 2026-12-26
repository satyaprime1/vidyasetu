"""VidyaSetu hybrid offline-first AI module for Class 8 Telugu & English learning."""

from .assistant import AIResponse, VidyaSetuAssistant, ask_assistant
from .cache import AIResponseCache, build_cache_key
from .config import AIConfig, get_ai_config
from .offline_assistant import find_predefined_explanation, search_downloaded_lessons
from .prompts import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)

__all__ = [
    "AIConfig",
    "AIResponse",
    "AIResponseCache",
    "PROMPT_TYPES",
    "SUPPORTED_LANGUAGES",
    "VidyaSetuAssistant",
    "ask_assistant",
    "build_cache_key",
    "build_prompt",
    "find_predefined_explanation",
    "get_ai_config",
    "normalize_prompt_type",
    "search_downloaded_lessons",
]
