"""Real wall-clock latency measurement helper using time.perf_counter()."""

from __future__ import annotations

import time
from typing import Any, Callable


def measure_latency(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> tuple[Any, float]:
    """Execute fn and return (result, elapsed_ms)."""

    start = time.perf_counter()
    result = fn(*args, **kwargs)
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
    return result, elapsed_ms
