"""VidyaSetu hybrid offline-first AI module for Class 8 Telugu & English learning."""

from .assistant import VidyaSetuAssistant, ask_assistant
from .cache import AIResponseCache, build_cache_key
from .config import AIConfig, get_ai_config
from .gemini_service import GeminiResult, GeminiService
from .offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)
from .prompts import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)
from .response_handler import (
    AIResponse,
    build_error_response,
    build_success_response,
    classify_gemini_exception,
)

__all__ = [
    "AIConfig",
    "AIResponse",
    "AIResponseCache",
    "GeminiResult",
    "GeminiService",
    "PROMPT_TYPES",
    "SUPPORTED_LANGUAGES",
    "VidyaSetuAssistant",
    "ask_assistant",
    "build_cache_key",
    "build_error_response",
    "build_prompt",
    "build_success_response",
    "classify_gemini_exception",
    "find_predefined_explanation",
    "get_ai_config",
    "normalize_prompt_type",
    "rule_based_offline_help",
    "search_downloaded_lessons",
]
