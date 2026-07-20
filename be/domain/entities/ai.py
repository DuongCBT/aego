import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.ai import ConversationStatus, MessageRole, SuggestionStatus, SuggestionType


@dataclass(slots=True)
class AIMessage:
    """id is a MongoDB ObjectId string, not a UUID: conversations/messages
    are Mongo-native (docs/05-database/06-mongodb-schema.md) with no
    PostgreSQL shadow row, unlike every Postgres-backed entity elsewhere in
    this codebase. id is None until the repository persists it."""

    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime
    id: str | None = None
    tokens: int | None = None
    # RAG citations attached to this message (docs/08-ai/04-rag-design.md
    # §18), same dict shape as AISuggestion.references. Always empty for
    # user messages and for assistant replies generated without RAG context.
    citations: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        conversation_id: str,
        role: MessageRole,
        content: str,
        tokens: int | None = None,
        citations: list[dict[str, Any]] | None = None,
    ) -> "AIMessage":
        return cls(
            conversation_id=conversation_id,
            role=role,
            content=content,
            created_at=datetime.now(timezone.utc),
            tokens=tokens,
            citations=citations or [],
        )


@dataclass(slots=True)
class AIConversation:
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    title: str
    status: ConversationStatus
    created_at: datetime
    updated_at: datetime
    id: str | None = None

    @classmethod
    def create(cls, workspace_id: uuid.UUID, user_id: uuid.UUID, title: str) -> "AIConversation":
        now = datetime.now(timezone.utc)
        return cls(
            workspace_id=workspace_id,
            user_id=user_id,
            title=title,
            status=ConversationStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)

    def archive(self) -> None:
        self.status = ConversationStatus.ARCHIVED
        self.touch()


@dataclass(slots=True)
class AISuggestion:
    """AI output is always a Draft until a human accepts it
    (docs/08-ai/01-ai-capabilities.md: 'AI never automatically replaces
    human approval'). Accepting/rejecting only changes this record's own
    status - materializing an accepted suggestion into a real Policy/
    PolicyVersion is a separate, explicit action in the owning module
    (e.g. PolicyService), not performed here."""

    policy_version_id: str
    suggestion_type: SuggestionType
    status: SuggestionStatus
    content: dict[str, Any]
    created_at: datetime
    id: str | None = None
    confidence: float | None = None
    references: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        policy_version_id: str,
        suggestion_type: SuggestionType,
        content: dict[str, Any],
        *,
        confidence: float | None = None,
        references: list[dict[str, Any]] | None = None,
    ) -> "AISuggestion":
        return cls(
            policy_version_id=policy_version_id,
            suggestion_type=suggestion_type,
            status=SuggestionStatus.GENERATED,
            content=content,
            created_at=datetime.now(timezone.utc),
            confidence=confidence,
            references=references or [],
        )

    def accept(self) -> None:
        if self.status not in (SuggestionStatus.GENERATED, SuggestionStatus.REVIEWED):
            raise InvalidStateTransitionError(f"Cannot accept a suggestion in status {self.status}")
        self.status = SuggestionStatus.ACCEPTED

    def reject(self) -> None:
        if self.status not in (SuggestionStatus.GENERATED, SuggestionStatus.REVIEWED):
            raise InvalidStateTransitionError(f"Cannot reject a suggestion in status {self.status}")
        self.status = SuggestionStatus.REJECTED
