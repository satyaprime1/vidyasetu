"""Context-aware, TTL-enabled local response cache for VidyaSetu."""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_TTL_SECONDS = 7 * 24 * 60 * 60  # 7 days


def _normalize_question(question: str) -> str:
    return re.sub(r"\s+", " ", (question or "").strip().lower())


def build_cache_key(
    question: str,
    language: str,
    response_type: str,
    *,
    subject: str | None = None,
    lesson_id: str | None = None,
    context_fingerprint: str | None = None,
) -> str:
    """Create a deterministic key scoped by language, type, and lesson/subject context."""

    subj = (subject or "").strip().lower()
    lid = (lesson_id or "").strip().lower()
    ctx = (context_fingerprint or "").strip().lower()
    return (
        f"{response_type.strip().lower()}::{language.strip().lower()}::"
        f"{subj}::{lid}::{ctx}::{_normalize_question(question)}"
    )


class AIResponseCache:
    """Persistent JSON cache with TTL expiration and context-safe invalidation."""

    def __init__(
        self,
        cache_path: Path | str | None = None,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
    ) -> None:
        self.cache_path = Path(cache_path) if cache_path is not None else None
        self.ttl_seconds = max(1, int(ttl_seconds))
        self._entries: dict[str, dict[str, Any]] = {}
        self.hits: int = 0
        self.misses: int = 0
        if self.cache_path is not None:
            self._load()

    def _load(self) -> None:
        if self.cache_path is None or not self.cache_path.exists():
            return
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._entries = data
        except (OSError, json.JSONDecodeError):
            self._entries = {}

    def _save(self) -> None:
        if self.cache_path is None:
            return
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(
                json.dumps(self._entries, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def get(
        self,
        question: str,
        language: str,
        response_type: str,
        *,
        subject: str | None = None,
        lesson_id: str | None = None,
        context_fingerprint: str | None = None,
        now_epoch: float | None = None,
    ) -> dict[str, Any] | None:
        """Return a valid, unexpired cached entry if present, otherwise None."""

        key = build_cache_key(
            question,
            language,
            response_type,
            subject=subject,
            lesson_id=lesson_id,
            context_fingerprint=context_fingerprint,
        )
        entry = self._entries.get(key)
        if not isinstance(entry, dict) or not entry.get("response_text"):
            self.misses += 1
            return None

        expires_at = entry.get("expires_at")
        current_ts = time.time() if now_epoch is None else now_epoch
        if isinstance(expires_at, (int, float)) and current_ts > expires_at:
            self._entries.pop(key, None)
            self._save()
            self.misses += 1
            return None

        self.hits += 1
        return entry

    def set(
        self,
        question: str,
        language: str,
        response_type: str,
        response_text: str,
        model: str,
        *,
        subject: str | None = None,
        lesson_id: str | None = None,
        context_fingerprint: str | None = None,
        now_epoch: float | None = None,
    ) -> None:
        """Store a successful response with expiration metadata."""

        if not response_text or not response_text.strip():
            return
        current_ts = time.time() if now_epoch is None else now_epoch
        key = build_cache_key(
            question,
            language,
            response_type,
            subject=subject,
            lesson_id=lesson_id,
            context_fingerprint=context_fingerprint,
        )
        self._entries[key] = {
            "question_normalized": _normalize_question(question),
            "response_text": response_text.strip(),
            "language": language.strip().lower(),
            "response_type": response_type.strip().lower(),
            "subject": (subject or "").strip() or None,
            "lesson_id": (lesson_id or "").strip() or None,
            "context_fingerprint": context_fingerprint,
            "cached_from_model": model,
            "cached_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_at": current_ts + self.ttl_seconds,
        }
        self._save()

    def find_relevant_cached(
        self,
        question: str,
        language: str,
        response_type: str,
        *,
        subject: str | None = None,
        lesson_id: str | None = None,
        min_overlap: int = 2,
        now_epoch: float | None = None,
    ) -> dict[str, Any] | None:
        """Find a relevant unexpired cached explanation in compatible language/lesson/subject."""

        q_tokens = {
            tok for tok in re.findall(r"[\w\u0C00-\u0C7F]+", _normalize_question(question))
            if len(tok) >= 3
        }
        if not q_tokens:
            return None

        clean_lang = language.strip().lower()
        clean_type = response_type.strip().lower()
        clean_subj = (subject or "").strip().lower() or None
        clean_lid = (lesson_id or "").strip().lower() or None
        current_ts = time.time() if now_epoch is None else now_epoch

        best_score = 0
        best_entry: dict[str, Any] | None = None

        for entry in self._entries.values():
            if not isinstance(entry, dict) or not entry.get("response_text"):
                continue
            expires_at = entry.get("expires_at")
            if isinstance(expires_at, (int, float)) and current_ts > expires_at:
                continue
            if entry.get("language") != clean_lang or entry.get("response_type") != clean_type:
                continue

            entry_lid = (entry.get("lesson_id") or "").strip().lower() or None
            entry_subj = (entry.get("subject") or "").strip().lower() or None
            if clean_lid and entry_lid and clean_lid != entry_lid:
                continue
            if clean_subj and entry_subj and clean_subj != entry_subj:
                continue

            cached_q = str(entry.get("question_normalized") or "")
            c_tokens = {
                tok for tok in re.findall(r"[\w\u0C00-\u0C7F]+", cached_q)
                if len(tok) >= 3
            }
            overlap = len(q_tokens & c_tokens)
            if overlap >= min_overlap and overlap > best_score:
                best_score = overlap
                best_entry = entry

        return best_entry

    def invalidate(self, *, lesson_id: str | None = None, subject: str | None = None) -> int:
        """Invalidate cached entries matching lesson_id and/or subject; returns removed count."""

        if lesson_id is None and subject is None:
            return 0

        to_delete: list[str] = []
        for key, entry in self._entries.items():
            if not isinstance(entry, dict):
                continue
            lid_match = lesson_id is None or entry.get("lesson_id") == lesson_id
            subj_match = subject is None or entry.get("subject") == subject
            if lid_match and subj_match:
                to_delete.append(key)

        for key in to_delete:
            del self._entries[key]
        if to_delete:
            self._save()
        return len(to_delete)

    def invalidate_on_lesson_change(self, lesson_id: str, new_context_fingerprint: str) -> int:
        """Remove stale cached entries for lesson_id whose context_fingerprint changed."""

        if not lesson_id:
            return 0
        to_delete: list[str] = []
        for key, entry in self._entries.items():
            if not isinstance(entry, dict):
                continue
            if entry.get("lesson_id") == lesson_id and entry.get("context_fingerprint") != new_context_fingerprint:
                to_delete.append(key)
        for key in to_delete:
            del self._entries[key]
        if to_delete:
            self._save()
        return len(to_delete)

    def get_stats(self) -> dict[str, Any]:
        """Return actual observed cache hit/miss counts and entry count."""

        total = self.hits + self.misses
        hit_rate = round((self.hits / total) * 100, 1) if total > 0 else 0.0
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_percent": hit_rate,
            "entries": len(self._entries),
        }

    def clear(self) -> None:
        """Clear all cached entries."""

        self._entries.clear()
        self._save()
