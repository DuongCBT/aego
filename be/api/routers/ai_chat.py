import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.dependencies.rate_limit import rate_limit
from api.schemas.ai import (
    AIConversationResponse,
    AIMessageResponse,
    SendMessageRequest,
    StartConversationRequest,
)
from api.schemas.common import ApiResponse
from application.services.chat_service import ChatService
from application.services.rag_retrieval_service import RagRetrievalService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import AIProviderError, AIProviderUnavailableError, EntityNotFoundError
from domain.services.prompt_templates import PromptTemplateRegistry
from domain.value_objects.permissions import Permissions
from infrastructure.ai.embedding_provider_factory import create_embedding_provider
from infrastructure.ai.provider_factory import create_model_provider
from infrastructure.repositories.mongo_ai_conversation_repository import (
    MongoAIConversationRepository,
)
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_rag_chunk_repository import PostgresRagChunkRepository

router = APIRouter(prefix="/ai/conversations", tags=["ai-chat"])

# Stricter throttle for AI generation calls specifically (docs/07-security/
# 01-security-model.md §23), layered on top of the general per-API-request
# cap RateLimitMiddleware already applies to every /api/v1 route.
_ai_rate_limited = [Depends(rate_limit("ai", limit=get_settings().rate_limit_ai_per_minute, window_seconds=60))]


def _build_chat_service(session: AsyncSession) -> ChatService:
    return ChatService(
        conversation_repository=MongoAIConversationRepository(),
        model_provider=create_model_provider(get_settings()),
        prompt_templates=PromptTemplateRegistry(),
        audit_log_repository=PostgresAuditLogRepository(session),
        rag_retrieval_service=_build_rag_retrieval_service_or_none(session),
    )


def _build_rag_retrieval_service_or_none(session: AsyncSession) -> RagRetrievalService | None:
    """Chat works with or without RAG configured (docs §29: RAG is
    'transparent', not a hard dependency of chat). If no embedding provider
    API key is set, chat silently falls back to its pre-RAG behavior instead
    of failing every message."""
    settings = get_settings()
    try:
        embedder = create_embedding_provider(settings)
    except AIProviderUnavailableError:
        return None
    return RagRetrievalService(
        chunk_repository=PostgresRagChunkRepository(session),
        embedding_provider=embedder,
        audit_log_repository=PostgresAuditLogRepository(session),
        default_top_k=settings.rag_default_top_k,
        vector_weight=settings.rag_vector_weight,
        keyword_weight=settings.rag_keyword_weight,
    )


@router.post("", response_model=ApiResponse[AIConversationResponse], status_code=status.HTTP_201_CREATED)
async def start_conversation(
    payload: StartConversationRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_CHAT))],
) -> ApiResponse[AIConversationResponse]:
    service = _build_chat_service(session)
    conversation = await service.start_conversation(current_user.workspace_id, current_user.id, payload.title)
    return ApiResponse(data=AIConversationResponse.from_conversation(conversation))


@router.get("", response_model=ApiResponse[list[AIConversationResponse]])
async def list_conversations(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_CHAT))],
) -> ApiResponse[list[AIConversationResponse]]:
    service = _build_chat_service(session)
    conversations = await service.list_conversations(current_user.workspace_id, current_user.id)
    return ApiResponse(data=[AIConversationResponse.from_conversation(c) for c in conversations])


@router.get("/{conversation_id}/messages", response_model=ApiResponse[list[AIMessageResponse]])
async def list_messages(
    conversation_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_CHAT))],
) -> ApiResponse[list[AIMessageResponse]]:
    service = _build_chat_service(session)
    try:
        messages = await service.list_messages(current_user.workspace_id, current_user.id, conversation_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=[AIMessageResponse.from_message(m) for m in messages])


@router.post(
    "/{conversation_id}/messages", response_model=ApiResponse[AIMessageResponse],
    dependencies=_ai_rate_limited,
)
async def send_message(
    conversation_id: str,
    payload: SendMessageRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_CHAT))],
) -> ApiResponse[AIMessageResponse]:
    service = _build_chat_service(session)
    try:
        reply = await service.send_message(
            current_user.workspace_id, current_user.id, conversation_id, payload.content, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=AIMessageResponse.from_message(reply))


@router.post("/{conversation_id}/messages/stream", dependencies=_ai_rate_limited)
async def send_message_streaming(
    conversation_id: str,
    payload: SendMessageRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AI_CHAT))],
) -> StreamingResponse:
    """Streaming Response: Server-Sent Events, one `data:` line per chunk of
    model output, terminated by a `data: [DONE]` sentinel. The full reply is
    persisted to Conversation Memory server-side once the stream completes
    (see ChatService.send_message_streaming), regardless of whether the
    client stays connected that long."""
    service = _build_chat_service(session)

    try:
        await service.list_messages(current_user.workspace_id, current_user.id, conversation_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    async def event_source():
        try:
            async for delta in service.send_message_streaming(
                current_user.workspace_id, current_user.id, conversation_id, payload.content, current_user.id
            ):
                yield f"data: {json.dumps({'delta': delta})}\n\n"
            await session.commit()
        except AIProviderError as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(event_source(), media_type="text/event-stream")
