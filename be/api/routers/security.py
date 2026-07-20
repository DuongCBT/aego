from typing import Annotated

from fastapi import APIRouter, Depends

from api.dependencies.auth import require_permission
from api.schemas.common import ApiResponse
from api.schemas.security import DataClassificationEntryResponse, DataClassificationRegistryResponse
from domain.entities.user import User
from domain.services.data_classification_registry import (
    full_registry,
    requires_audit,
    requires_encryption,
    requires_rbac,
)
from domain.value_objects.permissions import Permissions

router = APIRouter(prefix="/security", tags=["security"])


@router.get("/data-classification", response_model=ApiResponse[DataClassificationRegistryResponse])
async def get_data_classification_registry(
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_READ))],
) -> ApiResponse[DataClassificationRegistryResponse]:
    """Reference/governance endpoint (docs/07-security/04-data-classification.md
    §27 Governance): the static resource-type -> classification-level table,
    plus the handling requirements each level implies (§18). Gated by
    audit.read since the same roles that need audit visibility (Auditor,
    Compliance Officer, Security Engineer) are the ones who need this."""
    items = [
        DataClassificationEntryResponse(
            resource_type=resource_type,
            classification=classification,
            requires_encryption=requires_encryption(classification),
            requires_audit=requires_audit(classification),
            requires_rbac=requires_rbac(classification),
        )
        for resource_type, classification in sorted(full_registry().items())
    ]
    return ApiResponse(data=DataClassificationRegistryResponse(items=items))
