"""Structured JSON recovery for malformed or fenced LLM responses."""

from __future__ import annotations

import json
import re
from typing import Any


def recover_structured_json(raw_text: str) -> dict[str, Any]:
    """Recover JSON from markdown fences, surrounding prose, or trailing commas."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return {"ok": False, "data": None, "error": "empty_response"}

    text = raw_text.strip()
    # Strip ```json ... ``` fences if present
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    for candidate in (text, _extract_braced_block(text)):
        if not candidate:
            continue
        cleaned = re.sub(r",\s*([}\]])", r"\1", candidate)
        try:
            parsed = json.loads(cleaned)
            return {"ok": True, "data": parsed, "error": None}
        except json.JSONDecodeError:
            continue

    return {"ok": False, "data": None, "error": "unrecoverable_json"}


def _extract_braced_block(text: str) -> str | None:
    obj_start = text.find("{")
    obj_end = text.rfind("}")
    if obj_start != -1 and obj_end > obj_start:
        return text[obj_start : obj_end + 1]
    arr_start = text.find("[")
    arr_end = text.rfind("]")
    if arr_start != -1 and arr_end > arr_start:
        return text[arr_start : arr_end + 1]
    return None
