from datetime import datetime
from typing import Any

from beanie import Document
from pydantic import ConfigDict, Field


class BuilderDocument(Document):
    """React-Flow-style canvas (nodes/edges/viewport) for one PolicyVersion.

    Python attributes stay snake_case (project convention); `by_alias`
    serialization uses camelCase field names to match both the documented
    Mongo naming convention (docs/05-database/06-mongodb-schema.md) and the
    $jsonSchema validator in infrastructure/database/migrations/mongodb/
    init_collections.js, which requires `policyVersionId` etc."""

    model_config = ConfigDict(populate_by_name=True)

    schema_version: int = Field(default=1, alias="schemaVersion")
    policy_version_id: str = Field(alias="policyVersionId")
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)
    viewport: dict[str, Any] = Field(default_factory=dict)
    layout: dict[str, Any] = Field(default_factory=dict)
    updated_at: datetime = Field(alias="updatedAt")

    class Settings:
        name = "builder_documents"
        bson_encoders: dict[type, Any] = {}
        use_state_management = True
