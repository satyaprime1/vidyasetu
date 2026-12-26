"""VidyaSetu hybrid offline-first, context-aware, adaptive AI module."""

from .adaptive_engine import analyze_student_performance
from .assistant import VidyaSetuAssistant, ask_assistant
from .cache_manager import AIResponseCache, DEFAULT_TTL_SECONDS, build_cache_key
from .config import AIConfig, get_ai_config
from .context_manager import (
    LearningContext,
    MAX_CONVERSATION_TURNS,
    build_context_from_dict,
    check_lesson_relevance,
    is_ambiguous_question,
    trim_conversation_history,
)
from .evaluator import REPRESENTATIVE_BENCHMARK_QUESTIONS, evaluate_ai_response
from .evaluation_runner import run_evaluation_suite
from .gemini_service import GeminiResult, GeminiService
from .language_handler import (
    LanguageResolution,
    check_output_language_consistency,
    detect_language,
    resolve_language,
)
from .offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)
from .offline_engine import resolve_offline_hierarchy
from .relevance_ranker import rank_lesson_matches
from .safety_checker import check_grounding_risk, check_input_safety
from .terminology_manager import (
    find_matching_terms,
    format_terminology_hint,
    load_educational_terms,
)
from .prompt_engine import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)
from .quiz_generator import (
    build_adaptive_quiz_prompt,
    get_offline_quiz,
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
    "MAX_CONVERSATION_TURNS",
    "PROMPT_TYPES",
    "REPRESENTATIVE_BENCHMARK_QUESTIONS",
    "SUPPORTED_LANGUAGES",
    "VidyaSetuAssistant",
    "analyze_student_performance",
    "ask_assistant",
    "build_adaptive_quiz_prompt",
    "build_cache_key",
    "build_context_from_dict",
    "build_error_response",
    "build_prompt",
    "build_success_response",
    "check_grounding_risk",
    "check_input_safety",
    "check_lesson_relevance",
    "check_output_language_consistency",
    "classify_gemini_exception",
    "detect_language",
    "evaluate_ai_response",
    "find_matching_terms",
    "find_predefined_explanation",
    "format_terminology_hint",
    "get_ai_config",
    "get_offline_quiz",
    "grade_quiz_attempt",
    "is_ambiguous_question",
    "load_educational_terms",
    "normalize_prompt_type",
    "parse_json_strict",
    "parse_practice_questions",
    "rank_lesson_matches",
    "recommend_revision_topics",
    "resolve_language",
    "resolve_offline_hierarchy",
    "rule_based_offline_help",
    "run_evaluation_suite",
    "search_downloaded_lessons",
    "trim_conversation_history",
    "validate_ai_response_payload",
    "validate_concept_explanation",
    "validate_mcq_list",
    "validate_revision_notes",
    "validate_step_by_step",
]
