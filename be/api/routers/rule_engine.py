import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.rule_engine import (
    CreateMaskingRuleRequest,
    MaskingRuleListResponse,
    MaskingRuleResponse,
    SimulationReportResponse,
    SimulationRequest,
    UpdateMaskingRuleRequest,
)
from application.services.masking_rule_service import MaskingRuleService
from application.services.rule_engine_service import RuleEngineService
from domain.entities.user import User
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError, GraphValidationError
from domain.value_objects.permissions import Permissions
from domain.value_objects.sensitive_data_patterns import SENSITIVE_DATA_PATTERNS
from infrastructure.repositories.in_memory_dictionary_provider import InMemoryDictionaryProvider
from infrastructure.repositories.mongo_builder_repository import MongoBuilderRepository
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_masking_rule_repository import (
    PostgresMaskingRuleRepository,
)
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

# Same nesting as api/routers/builder.py - the simulator operates on that
# same PolicyVersion's saved canvas. Reference lookups (patterns/
# dictionaries) live at their own top-level path since they aren't scoped
# to any policy.
router = APIRouter(tags=["rule-engine"])

# The Rule Engine reuses builder.* permissions (docs/07-security/02-rbac.md
# §9) rather than introducing new codes: simulating is conceptually the same
# "test my graph" action as Validate, just against sample data instead of
# structural checks alone.
_dictionary_provider = InMemoryDictionaryProvider()


def _build_rule_engine_service(session: AsyncSession) -> RuleEngineService:
    return RuleEngineService(
        policy_repository=PostgresPolicyRepository(session),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        builder_repository=MongoBuilderRepository(),
        dictionary_provider=_dictionary_provider,
        audit_log_repository=PostgresAuditLogRepository(session),
    )


@router.post(
    "/policies/{policy_id}/versions/{version_id}/builder/simulate",
    response_model=ApiResponse[SimulationReportResponse],
)
async def simulate_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: SimulationRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_VALIDATE))],
) -> ApiResponse[SimulationReportResponse]:
    """Simulator: runs the saved canvas against up to 50 sample events and
    reports which Actions fire per event, plus any detected conflicts
    (e.g. ALLOW and BLOCK firing together). Nothing is persisted."""
    service = _build_rule_engine_service(session)
    try:
        report = await service.simulate(
            current_user.workspace_id, policy_id, version_id, current_user.id, payload.events
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GraphValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=SimulationReportResponse.from_report(report))


@router.get("/rule-engine/sensitive-data-patterns", response_model=ApiResponse[list[str]])
async def list_sensitive_data_patterns(
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_READ))],
) -> ApiResponse[list[str]]:
    """Built-in SENSITIVE_DATA condition pattern names the Builder UI can
    offer in a dropdown (e.g. when authoring a Condition node)."""
    return ApiResponse(data=sorted(SENSITIVE_DATA_PATTERNS.keys()))


@router.get("/rule-engine/dictionaries", response_model=ApiResponse[list[str]])
async def list_dictionaries(
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_READ))],
) -> ApiResponse[list[str]]:
    """Built-in DICTIONARY names. Workspace-managed custom dictionaries are
    a natural follow-up (CRUD + DB storage) not built here."""
    return ApiResponse(data=_dictionary_provider.list_names())


def _build_masking_rule_service(session: AsyncSession) -> MaskingRuleService:
    return MaskingRuleService(
        masking_rule_repository=PostgresMaskingRuleRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


@router.get("/rule-engine/masking-rules", response_model=ApiResponse[MaskingRuleListResponse])
async def list_masking_rules(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_READ))],
) -> ApiResponse[MaskingRuleListResponse]:
    service = _build_masking_rule_service(session)
    rules = await service.list_rules(current_user.workspace_id)
    return ApiResponse(data=MaskingRuleListResponse(items=[MaskingRuleResponse.from_entity(r) for r in rules]))


@router.post(
    "/rule-engine/masking-rules",
    response_model=ApiResponse[MaskingRuleResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_masking_rule(
    payload: CreateMaskingRuleRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RULE_ENGINE_MASKING_MANAGE))],
) -> ApiResponse[MaskingRuleResponse]:
    service = _build_masking_rule_service(session)
    rule = await service.create_rule(
        current_user.workspace_id, payload.name, payload.sensitive_type, payload.pattern,
        payload.replacement, current_user.id, use_token_vault=payload.use_token_vault,
    )
    await session.commit()
    return ApiResponse(data=MaskingRuleResponse.from_entity(rule))


@router.patch("/rule-engine/masking-rules/{rule_id}", response_model=ApiResponse[MaskingRuleResponse])
async def update_masking_rule(
    rule_id: uuid.UUID,
    payload: UpdateMaskingRuleRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RULE_ENGINE_MASKING_MANAGE))],
) -> ApiResponse[MaskingRuleResponse]:
    service = _build_masking_rule_service(session)
    try:
        rule = await service.update_rule(
            current_user.workspace_id, rule_id, current_user.id, name=payload.name,
            sensitive_type=payload.sensitive_type, pattern=payload.pattern, replacement=payload.replacement,
            use_token_vault=payload.use_token_vault, is_enabled=payload.is_enabled,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=MaskingRuleResponse.from_entity(rule))


@router.delete("/rule-engine/masking-rules/{rule_id}", response_model=ApiResponse[dict])
async def delete_masking_rule(
    rule_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RULE_ENGINE_MASKING_MANAGE))],
) -> ApiResponse[dict]:
    service = _build_masking_rule_service(session)
    try:
        await service.delete_rule(current_user.workspace_id, rule_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(rule_id), "deleted": True})
