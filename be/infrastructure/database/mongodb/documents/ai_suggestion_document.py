from datetime import datetime
from typing import Any

from beanie import Document
from pydantic import ConfigDict, Field


class AISuggestionDocument(Document):
    model_config = ConfigDict(populate_by_name=True)

    policy_version_id: str = Field(alias="policyVersionId")
    # Mongo field name is `type` (see init_collections.js), kept as
    # `suggestion_type` on the Python side to avoid shadowing the builtin.
    suggestion_type: str = Field(alias="type")
    status: str = "GENERATED"
    confidence: float | None = None
    content: dict[str, Any] = Field(default_factory=dict)
    references: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(alias="createdAt")

    class Settings:
        name = "ai_suggestions"
