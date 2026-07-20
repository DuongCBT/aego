from redis.asyncio import Redis

from domain.repositories.rate_limiter import RateLimiter, RateLimitResult

_KEY_PREFIX = "aego:ratelimit:"


class RedisRateLimiter(RateLimiter):
    """Fixed-window counter over Redis INCR+EXPIRE. Simpler than a sliding-
    window/token-bucket algorithm; acceptable for v1 since exact precision
    at window boundaries isn't a hard requirement, just abuse protection
    (docs/07-security/01-security-model.md §23)."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def check(self, key: str, *, limit: int, window_seconds: int) -> RateLimitResult:
        redis_key = f"{_KEY_PREFIX}{key}"
        count = await self._redis.incr(redis_key)
        if count == 1:
            await self._redis.expire(redis_key, window_seconds)
        if count <= limit:
            return RateLimitResult(allowed=True, retry_after_seconds=0)
        ttl = await self._redis.ttl(redis_key)
        return RateLimitResult(allowed=False, retry_after_seconds=max(ttl, 1))
