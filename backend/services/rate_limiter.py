"""Thread-safe in-memory sliding-window rate limiter for sensitive routes."""

import math
import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """In-memory per-key sliding-window rate limiter."""

    def __init__(self):
        self._lock = threading.Lock()
        self._buckets = defaultdict(deque)

    def check(self, key, limit, window_seconds=60.0):
        """Return (allowed: bool, retry_after_seconds: int)."""
        if limit <= 0:
            return False, int(math.ceil(window_seconds))
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(math.ceil(dq[0] + window_seconds - now)))
                return False, retry_after
            dq.append(now)
            return True, 0

    def reset(self):
        """Clear all tracked rate-limit buckets."""
        with self._lock:
            self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()


def reset_rate_limiter():
    """Reset the shared rate limiter (useful in automated tests)."""
    rate_limiter.reset()
