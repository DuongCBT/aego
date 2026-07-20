import uuid
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from domain.entities.ai import AIConversation, AIMessage
from domain.entities.audit_log import AuditLog
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.ai_conversation_repository import AIConversationRepository
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.model_provider import ChatMessage, CompletionRequest, ModelProvider
from domain.services.prompt_composer import ComposedPrompt, PromptContext, compose_prompt
from domain.services.prompt_templates import PromptTemplateRegistry
from domain.services.rag_citation import citations_to_references
from domain.services.rag_context_builder import build_knowledge_snippets
from domain.value_objects.ai import MessageRole

if TYPE_CHECKING:
    from application.services.rag_retrieval_service import RagRetrievalService

_CHAT_TEMPLATE_NAME = "chat_assistant"


class ChatService:
    """Conversation Memory + the AI Chat Assistant capability
    (docs/08-ai/01-ai-capabilities.md). Conversations/messages persist in
    MongoDB regardless of which ModelProvider answers a given message —
    provider identity is recorded per-message in the audit trail, not baked
    into the conversation itself, so switching providers mid-conversation
    (e.g. after an outage) doesn't corrupt history.

    RAG retrieval (docs/08-ai/04-rag-design.md §29: 'reusable across all AI
    capabilities') is injected as an OPTIONAL dependency: pass None (the
    default) to get the exact pre-RAG behavior unchanged - existing callers
    that construct ChatService without a retrieval service are unaffected."""

    def __init__(
        self,
        conversation_repository: AIConversationRepository,
        model_provider: ModelProvider,
        prompt_templates: PromptTemplateRegistry,
        audit_log_repository: AuditLogRepository,
        rag_retrieval_service: "RagRetrievalService | None" = None,
    ) -> None:
        self._conversations = conversation_repository
        self._model = model_provider
        self._templates = prompt_templates
        self._audit_logs = audit_log_repository
        self._rag = rag_retrieval_service

    async def start_conversation(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, title: str
    ) -> AIConversation:
        return await self._conversations.add_conversation(
            AIConversation.create(workspace_id, user_id, title)
        )

    async def list_conversations(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[AIConversation]:
        return await self._conversations.list_conversations(workspace_id, user_id)

    async def list_messages(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, conversation_id: str
    ) -> list[AIMessage]:
        conversation = await self._require_conversation(workspace_id, user_id, conversation_id)
        return await self._conversations.list_messages(conversation.id)  # type: ignore[arg-type]

    async def send_message(
        self,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: str,
        content: str,
        actor_id: uuid.UUID,
    ) -> AIMessage:
        conversation, provider_messages = await self._prepare_turn(
            workspace_id, user_id, conversation_id, content
        )
        composed, citations = await self._compose(workspace_id, content, actor_id)

        result = await self._model.complete(
            CompletionRequest(system_prompt=composed.system_prompt, messages=provider_messages)
        )

        assistant_message = await self._persist_reply(
            conversation, result.content, actor_id, result.provider.value,
            tokens=result.completion_tokens, citations=citations,
        )
        return assistant_message

    async def send_message_streaming(
        self,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        conversation_id: str,
        content: str,
        actor_id: uuid.UUID,
    ) -> AsyncIterator[str]:
        """Yields response text as it arrives; the full accumulated reply is
        persisted to Conversation Memory only once streaming completes, so a
        client disconnecting mid-stream never leaves a half-written message."""
        conversation, provider_messages = await self._prepare_turn(
            workspace_id, user_id, conversation_id, content
        )
        composed, citations = await self._compose(workspace_id, content, actor_id)

        accumulated: list[str] = []
        async for chunk in self._model.stream(
            CompletionRequest(system_prompt=composed.system_prompt, messages=provider_messages)
        ):
            accumulated.append(chunk.delta)
            yield chunk.delta

        await self._persist_reply(
            conversation, "".join(accumulated), actor_id, self._model.provider_name.value,
            citations=citations,
        )

    async def _prepare_turn(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, conversation_id: str, content: str
    ) -> tuple[AIConversation, list[ChatMessage]]:
        conversation = await self._require_conversation(workspace_id, user_id, conversation_id)
        history = await self._conversations.list_messages(conversation.id)  # type: ignore[arg-type]

        await self._conversations.add_message(
            AIMessage.create(conversation.id, MessageRole.USER, content)  # type: ignore[arg-type]
        )

        provider_messages = [ChatMessage(role=m.role, content=m.content) for m in history]
        provider_messages.append(ChatMessage(role=MessageRole.USER, content=content))
        return conversation, provider_messages

    async def _persist_reply(
        self,
        conversation: AIConversation,
        content: str,
        actor_id: uuid.UUID,
        provider_name: str,
        *,
        tokens: int | None = None,
        citations: list[dict[str, Any]] | None = None,
    ) -> AIMessage:
        assistant_message = await self._conversations.add_message(
            AIMessage.create(  # type: ignore[arg-type]
                conversation.id, MessageRole.ASSISTANT, content, tokens=tokens, citations=citations,
            )
        )
        conversation.touch()
        await self._conversations.update_conversation(conversation)

        # entity_id stays None: conversation ids are MongoDB ObjectIds, and
        # audit_log.entity_id is a PostgreSQL UUID column - the real id is
        # carried in `detail` instead (docs/05-database/02-table-design.md).
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "AIConversation", None, "AI_CHAT_MESSAGE",
                {"conversationId": conversation.id, "provider": provider_name},
            )
        )
        return assistant_message

    async def _compose(
        self, workspace_id: uuid.UUID, user_request: str, actor_id: uuid.UUID
    ) -> tuple[ComposedPrompt, list[dict[str, Any]]]:
        knowledge_snippets: list[str] = []
        references: list[dict[str, Any]] = []
        if self._rag is not None:
            chunks, citations = await self._rag.search(workspace_id, user_request, actor_id)
            knowledge_snippets = build_knowledge_snippets(chunks)
            references = citations_to_references(citations)

        template = self._templates.get(_CHAT_TEMPLATE_NAME)
        context = PromptContext(
            workspace_name=str(workspace_id), business_task="AI Chat",
            knowledge_snippets=knowledge_snippets, output_format="plain text",
        )
        composed = compose_prompt(template, {}, context, user_request)
        return composed, references

    async def _require_conversation(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, conversation_id: str
    ) -> AIConversation:
        conversation = await self._conversations.get_conversation(conversation_id)
        if conversation is None or conversation.workspace_id != workspace_id or conversation.user_id != user_id:
            raise EntityNotFoundError("AIConversation", conversation_id)
        return conversation
