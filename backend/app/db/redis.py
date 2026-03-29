"""Redis client for caching and rate limiting."""

from typing import Optional

import redis.asyncio as redis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Redis client instance
_redis_client: Optional[redis.Redis] = None


async def get_redis() -> redis.Redis:
    """Get Redis client instance."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client
    if _redis_client:
        await _redis_client.close()
        _redis_client = None


class RateLimiter:
    """Rate limiter using Redis."""

    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds

    async def is_allowed(self, key: str) -> tuple[bool, int]:
        """
        Check if action is allowed.
        Returns (is_allowed, current_count).
        """
        redis_client = await get_redis()
        current = await redis_client.incr(key)

        if current == 1:
            # First request, set expiry
            await redis_client.expire(key, self.window_seconds)

        ttl = await redis_client.ttl(key)
        if ttl < 0:
            # Key has no expiry, set it
            await redis_client.expire(key, self.window_seconds)

        return current <= self.limit, current

    async def get_count(self, key: str) -> int:
        """Get current count for key."""
        redis_client = await get_redis()
        count = await redis_client.get(key)
        return int(count) if count else 0
