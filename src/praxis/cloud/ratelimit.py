"""In-process per-key token-bucket rate limiter (stdlib only).

Thread-safe for the ThreadingHTTPServer gateway — lazy refill, no background thread.
Single-instance by design: buckets live in this process. ponytail: a shared store
(Redis, BSD-3) is the multi-instance swap behind the same `allow()` signature, not
built until we actually run more than one node.
"""
from __future__ import annotations

import threading
import time
from collections import OrderedDict


class TokenBucketLimiter:
    """`burst` tokens per key, refilled at `rate` tokens/sec. Each `allow()` spends one.

    The bucket map is LRU-capped at `max_keys` so a rotating-IP flood can't grow it
    without bound (the limiter must not become its own memory-exhaustion vector).
    """

    def __init__(self, rate_per_sec: float, burst: float, max_keys: int = 10_000):
        self.rate = float(rate_per_sec)
        self.burst = float(burst)
        self.max_keys = max_keys
        self._buckets: "OrderedDict[str, tuple[float, float]]" = OrderedDict()
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            tokens, last = self._buckets.get(key, (self.burst, now))
            tokens = min(self.burst, tokens + (now - last) * self.rate)  # lazy refill
            allowed = tokens >= 1.0
            if allowed:
                tokens -= 1.0
            self._buckets[key] = (tokens, now)
            self._buckets.move_to_end(key)
            while len(self._buckets) > self.max_keys:
                self._buckets.popitem(last=False)  # evict least-recently-seen
            return allowed


if __name__ == "__main__":  # ponytail self-check
    lim = TokenBucketLimiter(rate_per_sec=1.0, burst=3)
    assert [lim.allow("a", now=0.0) for _ in range(4)] == [True, True, True, False]
    assert lim.allow("a", now=1.0) is True and lim.allow("a", now=1.0) is False  # +1 token/s
    assert lim.allow("b", now=1.0) is True  # keys are independent
    print("ratelimit self-check ok")
