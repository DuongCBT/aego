import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UpdateWorkspaceRequest(BaseModel):
    name: str | None = Field(default=None, max_length=255, min_length=1)
    description: str | None = None
    settings: dict[str, Any] | None = None


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    status: str
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime
