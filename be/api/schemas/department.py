import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CreateDepartmentRequest(BaseModel):
    name: str = Field(max_length=255, min_length=1)
    description: str | None = None


class UpdateDepartmentRequest(BaseModel):
    name: str | None = Field(default=None, max_length=255, min_length=1)
    description: str | None = None


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
