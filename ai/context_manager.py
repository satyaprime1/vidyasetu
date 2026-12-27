"""Context-aware learning metadata, bounded conversation history, and relevance checks."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any

MAX_CONVERSATION_TURNS = 4


def _tokenize(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[\w\u0C00-\u0C7F]+", (text or "").lower()) if len(tok) >= 2}


def trim_conversation_history(
    history: list[dict[str, str]] | None,
    max_turns: int = MAX_CONVERSATION_TURNS,
) -> list[dict[str, str]]:
    """Keep only the most recent bounded turns with non-empty role/content."""

    if not history or max_turns <= 0:
        return []
    cleaned: list[dict[str, str]] = []
    for item in history:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "user").strip().lower()
        content = str(item.get("content") or "").strip()
        if content:
            cleaned.append({"role": role, "content": content[:400]})
    return cleaned[-max_turns:]


@dataclass(frozen=True)
class LearningContext:
    """Optional student, lesson, conversation, and progress context."""

    class_level: int = 8
    subject: str | None = None
    chapter: str | None = None
    lesson_id: str | None = None
    lesson_content: str | None = None
    preferred_language: str = "te"
    question_type: str = "explanation"
    conversation_history: tuple[dict[str, str], ...] = field(default_factory=tuple)
    learning_progress: dict[str, Any] | None = None

    def validate(self) -> None:
        """Validate class_level bounds if provided."""

        if not isinstance(self.class_level, int) or not (1 <= self.class_level <= 12):
            raise ValueError(f"Invalid class_level '{self.class_level}'. Expected integer between 1 and 12.")

    def context_mode(self) -> str:
        """Distinguish lesson-grounded answers from general educational answers."""

        if (self.lesson_content and self.lesson_content.strip()) or (self.lesson_id and self.lesson_id.strip()):
            return "lesson_based"
        return "general"

    def context_fingerprint(self) -> str:
        """Stable hash for cache keys so materially different contexts never collide."""

        raw = "|".join(
            [
                str(self.class_level),
                (self.subject or "").strip().lower(),
                (self.chapter or "").strip().lower(),
                (self.lesson_id or "").strip().lower(),
                (self.lesson_content or "").strip(),
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def has_lesson_text(self) -> bool:
        return bool(self.lesson_content and self.lesson_content.strip())


def is_ambiguous_question(question: str) -> bool:
    """Detect overly vague or single-token non-specific queries needing clarification."""

    clean = (question or "").strip()
    if not clean:
        return False
    tokens = _tokenize(clean)
    vague_terms = {"this", "that", "it", "help", "explain", "doubt", "question", "what", "why", "how"}
    if len(tokens) == 1 and next(iter(tokens)) in vague_terms:
        return True
    if len(clean) < 3:
        return True
    return False


def check_lesson_relevance(question: str, lesson_content: str | None) -> tuple[bool, str]:
    """Lightweight check whether question overlaps with supplied lesson_content."""

    if not lesson_content or not lesson_content.strip():
        return True, "no_lesson_content"

    q_tokens = _tokenize(question)
    l_tokens = _tokenize(lesson_content)
    if not q_tokens or not l_tokens:
        return True, "insufficient_tokens"

    overlap = q_tokens & l_tokens
    if overlap:
        return True, "relevant"
    return False, "outside_supplied_lesson"


def build_context_from_dict(data: dict[str, Any] | None) -> LearningContext:
    """Construct and validate a LearningContext from an API request payload."""

    payload = data or {}
    raw_class = payload.get("class_level", 8)
    try:
        class_level = int(raw_class) if raw_class is not None else 8
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid class_level '{raw_class}'. Expected integer.") from exc

    trimmed_history = tuple(trim_conversation_history(payload.get("conversation_history")))
    progress = payload.get("learning_progress") if isinstance(payload.get("learning_progress"), dict) else None

    ctx = LearningContext(
        class_level=class_level,
        subject=payload.get("subject"),
        chapter=payload.get("chapter"),
        lesson_id=payload.get("lesson_id"),
        lesson_content=payload.get("lesson_content") or payload.get("lesson_context"),
        preferred_language=str(payload.get("language") or payload.get("preferred_language") or "te"),
        question_type=str(payload.get("mode") or payload.get("response_type") or "explanation"),
        conversation_history=trimmed_history,
        learning_progress=progress,
    )
    ctx.validate()
    return ctx
