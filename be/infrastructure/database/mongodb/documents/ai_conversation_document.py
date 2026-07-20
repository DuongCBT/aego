from datetime import datetime

from beanie import Document
from pydantic import ConfigDict, Field


class AIConversationDocument(Document):
    model_config = ConfigDict(populate_by_name=True)

    workspace_id: str = Field(alias="workspaceId")
    user_id: str = Field(alias="userId")
    title: str
    status: str = "ACTIVE"
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    class Settings:
        name = "ai_conversations"
