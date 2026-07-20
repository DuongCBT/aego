import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis

from domain.repositories.refresh_token_store import RefreshTokenStore, StoredRefreshToken

# Key patterns: docs/05-database/08-redis-design.md §3.1
_TOKEN_KEY = "aego:auth:refresh:{jti}"
_USER_SET_KEY = "aego:auth:refresh:user:{user_id}"


class RedisRefreshTokenStore(RefreshTokenStore):
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def save(
        self,
        jti: str,
        *,
        user_id: uuid.UUID,
        workspace_id: uuid.UUID,
        ttl_seconds: int,
        rotated_from: str | None = None,
    ) -> None:
        token_key = _TOKEN_KEY.format(jti=jti)
        user_key = _USER_SET_KEY.format(user_id=user_id)
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.hset(
                token_key,
                mapping={
                    "user_id": str(user_id),
                    "workspace_id": str(workspace_id),
                    "issued_at": datetime.now(timezone.utc).isoformat(),
                    "rotated_from": rotated_from or "",
                },
            )
            pipe.expire(token_key, ttl_seconds)
            pipe.sadd(user_key, jti)
            pipe.expire(user_key, ttl_seconds)
            await pipe.execute()

    async def get(self, jti: str) -> StoredRefreshToken | None:
        data = await self._redis.hgetall(_TOKEN_KEY.format(jti=jti))
        if not data:
            return None
        return StoredRefreshToken(
            user_id=data["user_id"],
            workspace_id=data["workspace_id"],
            issued_at=data["issued_at"],
            rotated_from=data["rotated_from"],
        )

    async def revoke(self, jti: str) -> None:
        token_key = _TOKEN_KEY.format(jti=jti)
        data = await self._redis.hgetall(token_key)
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.delete(token_key)
            if data.get("user_id"):
                pipe.srem(_USER_SET_KEY.format(user_id=data["user_id"]), jti)
            await pipe.execute()

    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        user_key = _USER_SET_KEY.format(user_id=user_id)
        jtis = await self._redis.smembers(user_key)
        async with self._redis.pipeline(transaction=True) as pipe:
            for jti in jtis:
                pipe.delete(_TOKEN_KEY.format(jti=jti))
            pipe.delete(user_key)
            await pipe.execute()
