"""Local JSON cache for storing useful AI explanations for offline reuse."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _normalize_question(question: str) -> str:
    collapsed = re.sub(r"\s+", " ", (question or "").strip().lower())
    return collapsed


def build_cache_key(question: str, language: str, response_type: str) -> str:
    """Create a deterministic normalized key for an AI explanation."""

    return f"{response_type.strip().lower()}::{language.strip().lower()}::{_normalize_question(question)}"


class AIResponseCache:
    """Lightweight file-backed (or in-memory) cache for offline access."""

    def __init__(self, cache_path: Path | str | None = None) -> None:
        self.cache_path = Path(cache_path) if cache_path is not None else None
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
            # Never crash core learning if a cache file is unreadable or corrupt.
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
    ) -> dict[str, Any] | None:
        """Return a cached entry if present, otherwise None."""

        key = build_cache_key(question, language, response_type)
        entry = self._entries.get(key)
        if not isinstance(entry, dict) or not entry.get("response_text"):
            return None
        return entry

    def set(
        self,
        question: str,
        language: str,
        response_type: str,
        response_text: str,
        model: str,
    ) -> None:
        """Store a successful response for future offline access."""

        if not response_text or not response_text.strip():
            return
        key = build_cache_key(question, language, response_type)
        self._entries[key] = {
            "response_text": response_text.strip(),
            "language": language.strip().lower(),
            "response_type": response_type.strip().lower(),
            "cached_from_model": model,
            "cached_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        self._save()

    def clear(self) -> None:
        """Clear all cached entries."""

        self._entries.clear()
        self._save()
