from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from api.dependencies.auth import CurrentUser
from infrastructure.cache.redis_client import get_redis
from infrastructure.security.redis_rate_limiter import RedisRateLimiter


def rate_limit(bucket: str, *, limit: int, window_seconds: int) -> Callable[..., Coroutine[Any, Any, None]]:
    """Stricter per-endpoint throttling layered on top of
    RateLimitMiddleware's general API-wide cap (docs/07-security/01-
    security-model.md §23: AI generation requests and file uploads need
    tighter limits than the general baseline). `bucket` namespaces the
    counter so e.g. AI usage and upload usage don't share one budget."""

    async def _check(current_user: CurrentUser) -> None:
        limiter = RedisRateLimiter(get_redis())
        try:
            result = await limiter.check(f"{bucket}:{current_user.id}", limit=limit, window_seconds=window_seconds)
        except RedisError:
            return  # fail open - see api/middleware/rate_limit_middleware.py
        if not result.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for '{bucket}' operations",
                headers={"Retry-After": str(result.retry_after_seconds)},
            )

    return _check
