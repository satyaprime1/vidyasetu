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
            return None

        expires_at = entry.get("expires_at")
        current_ts = time.time() if now_epoch is None else now_epoch
        if isinstance(expires_at, (int, float)) and current_ts > expires_at:
            self._entries.pop(key, None)
            self._save()
            return None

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

    def clear(self) -> None:
        """Clear all cached entries."""

        self._entries.clear()
        self._save()
