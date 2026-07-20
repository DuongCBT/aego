from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from domain.repositories.rate_limiter import RateLimiter


class RateLimitMiddleware(BaseHTTPMiddleware):
    """General API throttling (docs/07-security/01-security-model.md §23).
    Keyed by authenticated user id when the request already carries a
    decoded token (JWTAuthenticationMiddleware runs first and stashes it on
    request.state), otherwise by client IP - covers both authenticated
    abuse and unauthenticated hammering of public paths like /auth/login.
    Login failures specifically still go through the dedicated
    RedisLoginAttemptTracker lockout; this is the general-purpose backstop
    for every other endpoint (docs §23: 'API requests')."""

    def __init__(
        self, app, *, limiter: RateLimiter, limit: int, window_seconds: int,
    ) -> None:
        super().__init__(app)
        self._limiter = limiter
        self._limit = limit
        self._window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not request.url.path.startswith("/api/v1"):
            return await call_next(request)

        try:
            result = await self._limiter.check(
                f"api:{_identity_for(request)}", limit=self._limit, window_seconds=self._window_seconds
            )
        except RedisError:
            # Fail open: rate limiting is a defense-in-depth abuse guard, not
            # an authorization decision - an unreachable Redis must not turn
            # into a total API outage (docs §3 'Fail Secure' governs
            # security decisions like auth, not availability of this layer).
            return await call_next(request)

        if not result.allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "error": {"code": "RATE_LIMIT_EXCEEDED", "message": "Too many requests"},
                },
                headers={"Retry-After": str(result.retry_after_seconds)},
            )
        return await call_next(request)


def _identity_for(request: Request) -> str:
    payload = getattr(request.state, "token_payload", None)
    if payload and "sub" in payload:
        return f"user:{payload['sub']}"
    client = request.client
    return f"ip:{client.host}" if client else "ip:unknown"
