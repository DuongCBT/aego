from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.middleware.jwt_authentication import JWTAuthenticationMiddleware
from api.middleware.rate_limit_middleware import RateLimitMiddleware
from api.middleware.request_context_middleware import RequestContextMiddleware
from api.routers import (
    ai_chat,
    ai_policy,
    audit_logs,
    auth,
    builder,
    compliance_assessment,
    compliance_catalog,
    compliance_evidence,
    dashboard,
    departments,
    files,
    notifications,
    policies,
    policy_versions,
    rag,
    roles,
    rule_engine,
    security,
    users,
    workspaces,
)
from config.settings import get_settings
from domain.exceptions.errors import (
    AccountLockedError,
    AIProviderError,
    AIProviderTransientError,
    AIProviderUnavailableError,
    AIResponseParseError,
    BusinessRuleViolationError,
    DomainError,
    DuplicateEntityError,
    EntityNotFoundError,
    GraphParseError,
    GraphValidationError,
    InvalidCredentialsError,
    InvalidStateTransitionError,
    PermissionDeniedError,
    FileOcrEngineUnavailableError,
    NotificationDeliveryError,
    NotificationDeliveryTransientError,
    NotificationTemplateRenderError,
    PromptRenderError,
    RagExtractionError,
    RagUnsupportedFormatError,
)
from infrastructure.cache.redis_client import close_redis, get_redis
from infrastructure.database.mongodb.connection import close_mongo_connection, connect_to_mongo
from infrastructure.security.redis_rate_limiter import RedisRateLimiter

_STATUS_BY_ERROR: dict[type[DomainError], int] = {
    EntityNotFoundError: 404,
    DuplicateEntityError: 409,
    InvalidCredentialsError: 401,
    PermissionDeniedError: 403,
    InvalidStateTransitionError: 409,
    AccountLockedError: 423,
    BusinessRuleViolationError: 422,
    GraphValidationError: 422,
    GraphParseError: 422,
    PromptRenderError: 422,
    AIProviderUnavailableError: 503,
    AIProviderTransientError: 503,
    AIResponseParseError: 502,
    AIProviderError: 502,
    RagUnsupportedFormatError: 422,
    RagExtractionError: 422,
    FileOcrEngineUnavailableError: 503,
    NotificationDeliveryError: 502,
    NotificationDeliveryTransientError: 502,
    NotificationTemplateRenderError: 422,
}

# One entry per router `tags=[...]` value (app/factory.py's include_router
# calls) plus the bare /health check - keeps Swagger UI's tag groups from
# showing up with no description.
_OPENAPI_TAGS: list[dict[str, str]] = [
    {"name": "auth", "description": "Login, token refresh, logout, and current-session identity."},
    {"name": "policies", "description": "Policy CRUD and lifecycle transitions (Draft -> Active -> Archived)."},
    {"name": "policy-versions", "description": "Immutable PolicyVersion snapshots: compare, restore, publish."},
    {"name": "builder", "description": "Visual Policy Builder graph: read, edit, validate, import/export."},
    {"name": "rule-engine", "description": "Sensitive-data pattern and dictionary reference catalog used by the Builder."},
    {"name": "users", "description": "User account management within a workspace."},
    {"name": "departments", "description": "Organizational department hierarchy."},
    {"name": "rbac", "description": "Roles and permissions (read-only catalog; assignment lives under /users)."},
    {"name": "workspace", "description": "Workspace (tenant) settings."},
    {"name": "audit", "description": "Audit Log search/export/retention and the User/Policy/AI Activity views."},
    {"name": "ai-chat", "description": "Conversational AI assistant (RAG-augmented when a knowledge base is configured)."},
    {"name": "ai-policy", "description": "AI-assisted policy generation, explanation, and gap detection."},
    {"name": "compliance", "description": "Framework/requirement/control catalog, templates, assessments, gap analysis, scoring, and coverage."},
    {"name": "rag", "description": "Knowledge base document upload, indexing, and retrieval powering AI features."},
    {"name": "files", "description": "Generic file storage: upload, versioning, virus scan, OCR, sharing."},
    {"name": "security", "description": "Security reference endpoints (data classification registry)."},
    {"name": "notifications", "description": "Email/Teams/Slack/Webhook/System notifications: templates, channel config, delivery queue."},
    {"name": "dashboard", "description": "Executive Dashboard: configurable widgets and their live data."},
    {"name": "health", "description": "Liveness check."},
]

_API_DESCRIPTION = (
    "AEGO — AI-powered Data Loss Prevention (DLP) Policy Management Platform. "
    "All endpoints are prefixed with /api/v1, require a Bearer JWT unless noted "
    "otherwise, and return the {success, data, timestamp} / {success, error, "
    "timestamp} envelope shown in the schemas below."
)


def _details_for(exc: DomainError) -> list[Any]:
    """Structured sub-issues for the ErrorDetail.details field, where the
    error carries more than a single message - empty list otherwise."""
    if isinstance(exc, GraphValidationError):
        return list(exc.issues)
    if isinstance(exc, NotificationTemplateRenderError):
        return list(exc.missing)
    return []


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await connect_to_mongo()
    yield
    await close_mongo_connection()
    await close_redis()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
        description=_API_DESCRIPTION,
        contact={"name": "AEGO Engineering"},
        license_info={"name": "Proprietary"},
        openapi_tags=_OPENAPI_TAGS,
    )
    # Pinned to 3.0.2 on request (not a FastAPI() constructor kwarg in this
    # version - it's an instance attribute read by app.openapi()). Caveat:
    # Pydantic v2 still emits JSON Schema Draft 2020-12 constructs
    # internally (e.g. `"type": ["string", "null"]` for Optional fields)
    # which FastAPI does not rewrite into 3.0's `nullable: true` form - the
    # version *string* in the emitted document says 3.0.2, but a strict
    # external 3.0 validator (Redocly lint, some codegen tools) may still
    # flag a handful of schemas. Swagger UI/ReDoc bundled here tolerate it
    # fine either way.
    app.openapi_version = "3.0.2"

    # Execution order (last add_middleware() call = outermost = runs
    # first): CORSMiddleware -> RequestContextMiddleware ->
    # JWTAuthenticationMiddleware -> RateLimitMiddleware -> routes. Rate
    # limiting runs after auth so it can key by user id when a token is
    # present, not just client IP.
    if settings.rate_limit_enabled:
        app.add_middleware(
            RateLimitMiddleware,
            limiter=RedisRateLimiter(get_redis()),
            limit=settings.rate_limit_requests_per_minute,
            window_seconds=60,
        )
    app.add_middleware(JWTAuthenticationMiddleware)
    # Correlation ID / IP / User-Agent are established before authentication
    # runs and are present even on a rejected (401/403) response
    # (docs/07-security/03-audit-log.md §13, §15).
    app.add_middleware(RequestContextMiddleware)
    # Outermost: must run before JWT auth so a browser's unauthenticated
    # CORS preflight (OPTIONS, no Authorization header) gets a valid
    # response instead of a 401, and so CORS headers are attached to every
    # response - including error responses raised deeper in the stack.
    origins = [origin.strip() for origin in settings.cors_allowed_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(policies.router, prefix="/api/v1")
    app.include_router(policy_versions.router, prefix="/api/v1")
    app.include_router(builder.router, prefix="/api/v1")
    app.include_router(rule_engine.router, prefix="/api/v1")
    app.include_router(users.router, prefix="/api/v1")
    app.include_router(departments.router, prefix="/api/v1")
    app.include_router(roles.router, prefix="/api/v1")
    app.include_router(workspaces.router, prefix="/api/v1")
    app.include_router(audit_logs.router, prefix="/api/v1")
    app.include_router(ai_chat.router, prefix="/api/v1")
    app.include_router(ai_policy.router, prefix="/api/v1")
    app.include_router(compliance_catalog.router, prefix="/api/v1")
    app.include_router(compliance_assessment.router, prefix="/api/v1")
    app.include_router(compliance_evidence.router, prefix="/api/v1")
    app.include_router(rag.router, prefix="/api/v1")
    app.include_router(files.router, prefix="/api/v1")
    app.include_router(security.router, prefix="/api/v1")
    app.include_router(notifications.router, prefix="/api/v1")
    app.include_router(dashboard.router, prefix="/api/v1")

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        status_code = _STATUS_BY_ERROR.get(type(exc), 400)
        return JSONResponse(
            status_code=status_code,
            content={
                "success": False,
                "error": {
                    "code": exc.__class__.__name__,
                    "message": str(exc),
                    "details": _details_for(exc),
                },
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Overrides FastAPI's default {"detail": [...]} shape so a 422 from
        # Pydantic request validation matches the same {success, error:
        # {code, message, details}} envelope every other error uses,
        # instead of a second, inconsistent format.
        details = [
            {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "error": {
                    "code": "RequestValidationError",
                    "message": "Request validation failed",
                    "details": details,
                },
            },
        )

    @app.head("/health", tags=["health"])
    async def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return app
