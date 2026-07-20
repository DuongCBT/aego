from datetime import datetime
from typing import Any

from beanie import Document, PydanticObjectId
from pydantic import ConfigDict, Field


class AIMessageDocument(Document):
    """conversation_id is a Mongo ObjectId (not a UUID string): both
    collections live in MongoDB, so referencing by native _id is idiomatic
    here — unlike cross-database references (e.g. BuilderDocument.policy_version_id),
    which must be UUID strings because PostgreSQL owns that id."""

    model_config = ConfigDict(populate_by_name=True)

    conversation_id: PydanticObjectId = Field(alias="conversationId")
    role: str
    content: str
    tokens: int | None = None
    citations: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(alias="createdAt")

    class Settings:
        name = "ai_messages"
