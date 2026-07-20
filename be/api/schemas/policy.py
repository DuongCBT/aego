import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from domain.value_objects.enums import PolicyStatus, Severity


class CreatePolicyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    severity: Severity

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "PII Exfiltration Prevention",
                "description": "Blocks outbound transfer of personally identifiable information.",
                "severity": "HIGH",
            }
        }
    )


class PolicyResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "workspace_id": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d",
                "name": "PII Exfiltration Prevention",
                "description": "Blocks outbound transfer of personally identifiable information.",
                "severity": "HIGH",
                "status": "ACTIVE",
                "current_version": 3,
                "owner_id": "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "created_at": "2026-01-15T09:00:00Z",
                "updated_at": "2026-07-01T11:30:00Z",
            }
        },
    )

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    severity: Severity
    status: PolicyStatus
    current_version: int
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class PolicyListResponse(BaseModel):
    items: list[PolicyResponse]
    page: int = Field(examples=[0])
    size: int = Field(examples=[20])
    total_elements: int = Field(examples=[57])
    total_pages: int = Field(examples=[3])
