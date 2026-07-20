"""Per-request context (docs/07-security/03-audit-log.md §13-§15:
Correlation ID, IP Address, User Agent, Session ID). Lives in infrastructure
(not domain) because it is a framework/ASGI-scoped concern, but is a plain
contextvar rather than a FastAPI Request so infrastructure code that has no
Request object (e.g. PostgresAuditLogRepository.add()) can still read it.

Populated by api/middleware/request_context_middleware.py (correlation_id,
ip_address, user_agent) and layered further by
api/middleware/jwt_authentication.py once the token is decoded
(session_id, workspace_id). Best-effort only: a background task created via
FastAPI BackgroundTasks that opens its own DB session after the response
has been sent may run outside this context, in which case enrichment
silently yields None fields rather than raising - callers that need
guaranteed attribution already pass actor_id explicitly."""

import contextvars
import uuid
from dataclasses import dataclass, replace


@dataclass(slots=True, frozen=True)
class RequestContext:
    correlation_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    session_id: str | None = None
    workspace_id: str | None = None


_EMPTY = RequestContext()
_current: contextvars.ContextVar[RequestContext] = contextvars.ContextVar(
    "aego_request_context", default=_EMPTY
)


def get_request_context() -> RequestContext:
    return _current.get()


def set_request_context(context: RequestContext) -> contextvars.Token:
    return _current.set(context)


def update_request_context(**changes: str | None) -> contextvars.Token:
    return _current.set(replace(_current.get(), **changes))


def reset_request_context(token: contextvars.Token) -> None:
    _current.reset(token)


def new_correlation_id() -> str:
    return uuid.uuid4().hex
