"""VidyaSetu hybrid offline-first, context-aware AI module."""

from .assistant import VidyaSetuAssistant, ask_assistant
from .cache_manager import AIResponseCache, DEFAULT_TTL_SECONDS, build_cache_key
from .config import AIConfig, get_ai_config
from .context_manager import (
    LearningContext,
    build_context_from_dict,
    check_lesson_relevance,
    is_ambiguous_question,
)
from .gemini_service import GeminiResult, GeminiService
from .language_handler import LanguageResolution, detect_language, resolve_language
from .offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)
from .offline_engine import resolve_offline_hierarchy
from .prompt_engine import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)
from .quiz_generator import (
    grade_quiz_attempt,
    parse_practice_questions,
    recommend_revision_topics,
)
from .response_handler import (
    AIResponse,
    build_error_response,
    build_success_response,
    classify_gemini_exception,
)
from .response_validator import (
    parse_json_strict,
    validate_ai_response_payload,
    validate_concept_explanation,
    validate_mcq_list,
    validate_revision_notes,
    validate_step_by_step,
)

__all__ = [
    "AIConfig",
    "AIResponse",
    "AIResponseCache",
    "DEFAULT_TTL_SECONDS",
    "GeminiResult",
    "GeminiService",
    "LanguageResolution",
    "LearningContext",
    "PROMPT_TYPES",
    "SUPPORTED_LANGUAGES",
    "VidyaSetuAssistant",
    "ask_assistant",
    "build_cache_key",
    "build_context_from_dict",
    "build_error_response",
    "build_prompt",
    "build_success_response",
    "check_lesson_relevance",
    "classify_gemini_exception",
    "detect_language",
    "find_predefined_explanation",
    "get_ai_config",
    "grade_quiz_attempt",
    "is_ambiguous_question",
    "normalize_prompt_type",
    "parse_json_strict",
    "parse_practice_questions",
    "recommend_revision_topics",
    "resolve_language",
    "resolve_offline_hierarchy",
    "rule_based_offline_help",
    "search_downloaded_lessons",
    "validate_ai_response_payload",
    "validate_concept_explanation",
    "validate_mcq_list",
    "validate_revision_notes",
    "validate_step_by_step",
]
