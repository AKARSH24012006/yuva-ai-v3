"""
Rate limiting via Redis (already a dependency for embedding caching) using a
fixed-window counter — simple, correct, and sufficient at this traffic
scale. Fails OPEN, not closed: if Redis is unreachable, requests are
allowed through rather than blocked — same resilience philosophy as the
embedding cache (Redis is a protection layer, not a hard dependency the
whole API goes down without).
"""
import time

from app.services.cache import redis_client


class RateLimitExceeded(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds
        super().__init__(f"Rate limit exceeded, retry after {retry_after_seconds}s")


def check_rate_limit(key: str, max_requests: int, window_seconds: int) -> None:
    """Raises RateLimitExceeded if `key` has exceeded `max_requests` within
    the current `window_seconds` window. No return value on success."""
    window_id = int(time.time()) // window_seconds
    redis_key = f"ratelimit:{key}:{window_id}"

    try:
        count = redis_client.incr(redis_key)
        if count == 1:
            redis_client.expire(redis_key, window_seconds)
    except Exception:
        return  # Redis down — fail open, don't block real traffic on a cache outage

    if count > max_requests:
        retry_after = window_seconds - (int(time.time()) % window_seconds)
        raise RateLimitExceeded(retry_after_seconds=retry_after)
