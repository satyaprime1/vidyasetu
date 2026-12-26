"""Backward-compatible re-export of prompt_engine symbols."""

from ai.language_handler import SUPPORTED_LANGUAGES
from ai.prompt_engine import (
    BASE_SYSTEM_INSTRUCTION,
    PROMPT_TEMPLATES,
    PROMPT_TYPES,
    PROMPT_TYPE_ALIASES,
    build_prompt,
    normalize_prompt_type,
)

__all__ = [
    "BASE_SYSTEM_INSTRUCTION",
    "PROMPT_TEMPLATES",
    "PROMPT_TYPES",
    "PROMPT_TYPE_ALIASES",
    "SUPPORTED_LANGUAGES",
    "build_prompt",
    "normalize_prompt_type",
]
