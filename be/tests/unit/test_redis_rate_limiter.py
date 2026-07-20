from infrastructure.security.redis_rate_limiter import RedisRateLimiter
from tests.fakes import FakeRedisClient


async def test_requests_within_limit_are_allowed():
    limiter = RedisRateLimiter(FakeRedisClient())
    for _ in range(5):
        result = await limiter.check("user:1", limit=5, window_seconds=60)
        assert result.allowed is True
        assert result.retry_after_seconds == 0


async def test_request_exceeding_limit_is_denied_with_retry_after():
    limiter = RedisRateLimiter(FakeRedisClient())
    for _ in range(3):
        await limiter.check("user:1", limit=3, window_seconds=60)

    result = await limiter.check("user:1", limit=3, window_seconds=60)

    assert result.allowed is False
    assert result.retry_after_seconds > 0


async def test_different_keys_have_independent_budgets():
    limiter = RedisRateLimiter(FakeRedisClient())
    for _ in range(3):
        await limiter.check("user:1", limit=3, window_seconds=60)

    # user:2 has made zero requests, so it should still be allowed even
    # though user:1 just exhausted its budget.
    result = await limiter.check("user:2", limit=3, window_seconds=60)
    assert result.allowed is True


async def test_window_is_set_only_on_first_request():
    client = FakeRedisClient()
    limiter = RedisRateLimiter(client)
    await limiter.check("user:1", limit=10, window_seconds=42)
    await limiter.check("user:1", limit=10, window_seconds=999)  # should not overwrite

    assert client._ttls["aego:ratelimit:user:1"] == 42
