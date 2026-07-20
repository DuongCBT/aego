from datetime import datetime
from typing import Any

from beanie import Document
from pydantic import Field


class PolicyDocument(Document):
    """Full content snapshot of one PolicyVersion. Immutable once its
    PolicyVersion is Published — edits always create a new document."""

    schema_version: int = 1
    policy_version_id: str
    workspace_id: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    rules: list[dict[str, Any]] = Field(default_factory=list)
    actions: list[dict[str, Any]] = Field(default_factory=list)
    exceptions: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    created_by: str

    class Settings:
        name = "policy_documents"
