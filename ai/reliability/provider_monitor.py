"""Provider latency, rate-limit, timeout, duplicate-request, and token monitor."""

from __future__ import annotations

import hashlib
import time
from typing import Any, Callable


class ProviderReliabilityMonitor:
    """Tracks latency, failures, duplicate suppression, and token usage for provider calls."""

    def __init__(self, *, duplicate_window_seconds: float = 10.0) -> None:
        self.duplicate_window_seconds = duplicate_window_seconds
        self._recent_responses: dict[str, tuple[float, Any]] = {}
        self.stats: dict[str, Any] = {
            "total_calls": 0,
            "cache_dedup_hits": 0,
            "timeouts": 0,
            "rate_limits": 0,
            "failures": 0,
            "total_latency_ms": 0.0,
            "total_tokens": 0,
        }

    @staticmethod
    def _prompt_hash(prompt_key: str, student_scope: str | None = None) -> str:
        scoped = f"{student_scope.strip()}::{prompt_key}" if student_scope else prompt_key
        return hashlib.sha256(scoped.strip().encode("utf-8")).hexdigest()[:16]

    def execute(
        self,
        prompt_key: str,
        fn: Callable[[], Any],
        *,
        student_scope: str | None = None,
        offline_mode: bool = False,
        offline_fallback: Any = None,
    ) -> dict[str, Any]:
        """Run provider call with duplicate suppression, latency tracking, and safe fallback."""
        if offline_mode:
            return {
                "ok": True,
                "source": "offline_fallback",
                "provider_called": False,
                "deduplicated": False,
                "latency_ms": 0.0,
                "result": offline_fallback,
                "error_code": None,
            }

        now = time.monotonic()
        key = self._prompt_hash(prompt_key, student_scope=student_scope)
        if key in self._recent_responses:
            ts, cached_res = self._recent_responses[key]
            if now - ts <= self.duplicate_window_seconds:
                self.stats["cache_dedup_hits"] += 1
                return {
                    "ok": True,
                    "source": "deduplicated_cache",
                    "provider_called": False,
                    "deduplicated": True,
                    "latency_ms": 0.0,
                    "result": cached_res,
                    "error_code": None,
                }

        self.stats["total_calls"] += 1
        start = time.perf_counter()
        try:
            res = fn()
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            self.stats["total_latency_ms"] += elapsed_ms
            if isinstance(res, dict) and res.get("tokens_used"):
                self.stats["total_tokens"] += int(res["tokens_used"])
            self._recent_responses[key] = (now, res)
            return {
                "ok": True,
                "source": "live_provider",
                "provider_called": True,
                "deduplicated": False,
                "latency_ms": elapsed_ms,
                "result": res,
                "error_code": None,
            }
        except TimeoutError:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            self.stats["timeouts"] += 1
            self.stats["failures"] += 1
            return {
                "ok": False,
                "source": "offline_fallback" if offline_fallback is not None else "provider_error",
                "provider_called": True,
                "deduplicated": False,
                "latency_ms": elapsed_ms,
                "result": offline_fallback,
                "error_code": "PROVIDER_TIMEOUT",
            }
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            msg = str(exc).lower()
            is_rate = "429" in msg or "rate" in msg or "quota" in msg
            if is_rate:
                self.stats["rate_limits"] += 1
            self.stats["failures"] += 1
            return {
                "ok": False,
                "source": "offline_fallback" if offline_fallback is not None else "provider_error",
                "provider_called": True,
                "deduplicated": False,
                "latency_ms": elapsed_ms,
                "result": offline_fallback,
                "error_code": "RATE_LIMIT" if is_rate else "PROVIDER_ERROR",
            }
