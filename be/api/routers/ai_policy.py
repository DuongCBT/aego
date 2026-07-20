import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.dependencies.rate_limit import rate_limit
from api.schemas.ai import (
    AISuggestionResponse,
    GeneratePolicyRequest,
    GeneratePolicyResponse,
    RecommendationRequest,
    RulesSummaryRequest,
)
from api.schemas.common import ApiResponse
from application.services.policy_explainer_service import PolicyExplainerService
from application.services.policy_generator_service import PolicyGeneratorService
from application.services.policy_optimizer_service import PolicyOptimizerService
from application.services.policy_service import PolicyService
from application.services.recommendation_service import RecommendationService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import AIResponseParseError, DuplicateEntityError, EntityNotFoundError
from domain.value_objects.permissions import Permissions
from infrastructure.ai.provider_factory import create_model_provider
from infrastructure.repositories.mongo_ai_suggestion_repository import MongoAISuggestionRepository
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

router = APIRouter(tags=["ai-policy"])

# Stricter throttle for AI generation calls (docs/07-security/01-security-
# model.md §23), on top of RateLimitMiddleware's general per-request cap.
_ai_rate_limited = [Depends(rate_limit("ai", limit=get_settings().rate_limit_ai_per_minute, window_seconds=60))]


def _build_generation_deps(session: AsyncSession):
    return (
        PostgresPolicyRepository(session),
        PostgresPolicyVersionRepository(session),
        MongoAISuggestionRepository(),
        create_model_provider(get_settings()),
        PostgresAuditLogRepository(session),
    )


@router.post(
    "/ai/policies/generate", response_model=ApiResponse[GeneratePolicyResponse],
    dependencies=_ai_rate_limited,
)
async def generate_policy(
    payload: GeneratePolicyRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_GENERATE))],
) -> ApiResponse[GeneratePolicyResponse]:
    """Policy Generator: creates a new Draft Policy from a natural-language
    requirement, with the AI's structured output stored as a reviewable
    AISuggestion (docs/03-domain/02-policy-lifecycle.md generation flow)."""
    policies, versions, suggestions, model, audit_logs = _build_generation_deps(session)
    policy_service = PolicyService(policies, versions, audit_logs)
    service = PolicyGeneratorService(policy_service, suggestions, model, audit_logs)
    try:
        policy, suggestion = await service.generate_policy(
            workspace_id=current_user.workspace_id,
            actor_id=current_user.id,
            requirement=payload.requirement,
            target_industry=payload.target_industry,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except AIResponseParseError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(
        data=GeneratePolicyResponse(
            policyId=policy.id, suggestion=AISuggestionResponse.from_suggestion(suggestion)
        )
    )


@router.post(
    "/policies/{policy_id}/versions/{version_id}/ai/optimize",
    response_model=ApiResponse[AISuggestionResponse],
    dependencies=_ai_rate_limited,
)
async def optimize_policy(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: RulesSummaryRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_IMPROVE))],
) -> ApiResponse[AISuggestionResponse]:
    policies, versions, suggestions, model, audit_logs = _build_generation_deps(session)
    service = PolicyOptimizerService(policies, versions, suggestions, model, audit_logs)
    suggestion = await _run_generation(
        service.optimize_policy(
            workspace_id=current_user.workspace_id, policy_id=policy_id, version_id=version_id,
            actor_id=current_user.id, current_rules_summary=payload.rules_summary,
        )
    )
    await session.commit()
    return ApiResponse(data=AISuggestionResponse.from_suggestion(suggestion))


@router.post(
    "/policies/{policy_id}/versions/{version_id}/ai/explain",
    response_model=ApiResponse[AISuggestionResponse],
    dependencies=_ai_rate_limited,
)
async def explain_policy(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: RulesSummaryRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_EXPLAIN))],
) -> ApiResponse[AISuggestionResponse]:
    policies, versions, suggestions, model, audit_logs = _build_generation_deps(session)
    service = PolicyExplainerService(policies, versions, suggestions, model, audit_logs)
    suggestion = await _run_generation(
        service.explain_policy(
            workspace_id=current_user.workspace_id, policy_id=policy_id, version_id=version_id,
            actor_id=current_user.id, current_rules_summary=payload.rules_summary,
        )
    )
    await session.commit()
    return ApiResponse(data=AISuggestionResponse.from_suggestion(suggestion))


@router.post(
    "/policies/{policy_id}/versions/{version_id}/ai/recommend",
    response_model=ApiResponse[AISuggestionResponse],
    dependencies=_ai_rate_limited,
)
async def recommend_for_policy(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: RecommendationRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_GAP))],
) -> ApiResponse[AISuggestionResponse]:
    policies, versions, suggestions, model, audit_logs = _build_generation_deps(session)
    service = RecommendationService(policies, versions, suggestions, model, audit_logs)
    suggestion = await _run_generation(
        service.recommend(
            workspace_id=current_user.workspace_id, policy_id=policy_id, version_id=version_id,
            actor_id=current_user.id, current_rules_summary=payload.rules_summary,
            compliance_frameworks=payload.compliance_frameworks,
        )
    )
    await session.commit()
    return ApiResponse(data=AISuggestionResponse.from_suggestion(suggestion))


async def _run_generation(coro):
    try:
        return await coro
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AIResponseParseError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
