import hashlib

from redis.asyncio import Redis

from domain.repositories.login_attempt_tracker import LoginAttemptTracker

# Key pattern: docs/05-database/08-redis-design.md §3.1 - email is hashed,
# never stored raw in a key.
_LOCKOUT_KEY = "aego:auth:lockout:{email_hash}"


def _key(email: str) -> str:
    email_hash = hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()
    return _LOCKOUT_KEY.format(email_hash=email_hash)


class RedisLoginAttemptTracker(LoginAttemptTracker):
    def __init__(self, redis: Redis, *, max_attempts: int, window_seconds: int) -> None:
        self._redis = redis
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds

    async def record_failure(self, email: str) -> int:
        key = _key(email)
        count = await self._redis.incr(key)
        # Refresh the window on every failure; the lock lasts window_seconds
        # from the most recent attempt.
        await self._redis.expire(key, self._window_seconds)
        return int(count)

    async def is_locked(self, email: str) -> bool:
        value = await self._redis.get(_key(email))
        return value is not None and int(value) >= self._max_attempts

    async def reset(self, email: str) -> None:
        await self._redis.delete(_key(email))
