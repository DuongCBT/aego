from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from config.settings import get_settings
from infrastructure.observability.request_context import update_request_context
from infrastructure.security.jwt_handler import TokenError, decode_token

# Paths reachable without a token. Everything else under /api/v1 requires a
# valid access token; non-API paths (docs, health) are not enforced here.
_PUBLIC_API_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
}


def _unauthorized(message: str) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={
            "success": False,
            "error": {"code": "UNAUTHORIZED", "message": message},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        headers={"WWW-Authenticate": "Bearer"},
    )


class JWTAuthenticationMiddleware(BaseHTTPMiddleware):
    """Authenticates every /api/v1 request before routing (docs/07-security:
    authentication precedes authorization). The decoded payload is stashed on
    request.state.token_payload; get_current_user reuses it instead of
    decoding twice. Authorization (RBAC) stays in the require_permission
    dependency - this middleware answers only "who", never "may"."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path
        if not path.startswith("/api/v1") or path in _PUBLIC_API_PATHS:
            return await call_next(request)

        authorization = request.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return _unauthorized("Missing bearer token")

        try:
            payload = decode_token(token, get_settings())
        except TokenError:
            return _unauthorized("Invalid or expired token")

        if payload.get("type") != "access":
            return _unauthorized("Invalid token type")

        request.state.token_payload = payload
        update_request_context(session_id=payload.get("jti"), workspace_id=payload.get("workspaceId"))
        return await call_next(request)
