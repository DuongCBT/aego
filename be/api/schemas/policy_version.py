import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from domain.value_objects.enums import PolicyVersionStatus


class PolicyVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    policy_id: uuid.UUID
    version_number: int
    status: PolicyVersionStatus
    builder_document_id: str | None
    policy_document_id: str | None
    ai_document_id: str | None
    created_by: uuid.UUID
    created_at: datetime
    published_at: datetime | None
