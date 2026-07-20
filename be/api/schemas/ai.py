import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.entities.ai import AIConversation, AIMessage, AISuggestion


class StartConversationRequest(BaseModel):
    title: str = Field(max_length=512, min_length=1)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=8000)


class AIMessageResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    conversation_id: str = Field(alias="conversationId")
    role: str
    content: str
    tokens: int | None
    citations: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(alias="createdAt")

    @classmethod
    def from_message(cls, message: AIMessage) -> "AIMessageResponse":
        return cls(
            id=message.id or "",
            conversationId=message.conversation_id,
            role=message.role.value,
            content=message.content,
            tokens=message.tokens,
            citations=message.citations,
            createdAt=message.created_at,
        )


class AIConversationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    workspace_id: uuid.UUID = Field(alias="workspaceId")
    user_id: uuid.UUID = Field(alias="userId")
    title: str
    status: str
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    @classmethod
    def from_conversation(cls, conversation: AIConversation) -> "AIConversationResponse":
        return cls(
            id=conversation.id or "",
            workspaceId=conversation.workspace_id,
            userId=conversation.user_id,
            title=conversation.title,
            status=conversation.status.value,
            createdAt=conversation.created_at,
            updatedAt=conversation.updated_at,
        )


class AISuggestionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    policy_version_id: str = Field(alias="policyVersionId")
    suggestion_type: str = Field(alias="suggestionType")
    status: str
    confidence: float | None
    content: dict[str, Any]
    references: list[dict[str, Any]]
    created_at: datetime = Field(alias="createdAt")

    @classmethod
    def from_suggestion(cls, suggestion: AISuggestion) -> "AISuggestionResponse":
        return cls(
            id=suggestion.id or "",
            policyVersionId=suggestion.policy_version_id,
            suggestionType=suggestion.suggestion_type.value,
            status=suggestion.status.value,
            confidence=suggestion.confidence,
            content=suggestion.content,
            references=suggestion.references,
            createdAt=suggestion.created_at,
        )


class GeneratePolicyRequest(BaseModel):
    requirement: str = Field(min_length=1, max_length=4000)
    target_industry: str = Field(alias="targetIndustry", max_length=255)

    model_config = ConfigDict(populate_by_name=True)


class GeneratePolicyResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    policy_id: uuid.UUID = Field(alias="policyId")
    suggestion: AISuggestionResponse


class RulesSummaryRequest(BaseModel):
    """Optimizer/Explainer take a plain-text summary of the current rules
    rather than the raw BuilderGraph: keeps the AI module decoupled from the
    Builder module's JSON shape, and the caller (frontend) already has the
    canvas loaded and can describe it however is most useful to the model."""

    rules_summary: str = Field(alias="rulesSummary", min_length=1, max_length=8000)

    model_config = ConfigDict(populate_by_name=True)


class RecommendationRequest(RulesSummaryRequest):
    compliance_frameworks: list[str] = Field(alias="complianceFrameworks", default_factory=list)
