from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from infrastructure.observability.request_context import (
    RequestContext,
    new_correlation_id,
    reset_request_context,
    set_request_context,
)

_CORRELATION_HEADER = "X-Correlation-ID"


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Outermost middleware (docs/07-security/03-audit-log.md §13
    Correlation ID, §15 Network Context): establishes Correlation ID / IP /
    User-Agent for every request before authentication runs, so even a
    rejected (401/403) request is traceable end-to-end. Session ID and
    Workspace ID are layered on afterward by JWTAuthenticationMiddleware
    once the token is decoded - this middleware doesn't know about tokens."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        correlation_id = request.headers.get(_CORRELATION_HEADER) or new_correlation_id()
        context = RequestContext(
            correlation_id=correlation_id,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        token = set_request_context(context)
        try:
            response = await call_next(request)
        finally:
            reset_request_context(token)
        response.headers[_CORRELATION_HEADER] = correlation_id
        return response
