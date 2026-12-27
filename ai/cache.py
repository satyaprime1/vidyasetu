"""Backward-compatible re-export of cache_manager symbols."""

from ai.cache_manager import AIResponseCache, DEFAULT_TTL_SECONDS, build_cache_key

__all__ = ["AIResponseCache", "DEFAULT_TTL_SECONDS", "build_cache_key"]
