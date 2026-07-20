import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.rag import (
    CitationResponse,
    ReindexResponse,
    RagDocumentListResponse,
    RagDocumentResponse,
    SearchRequest,
    SearchResponse,
    SearchResultItemResponse,
    UploadDocumentResponse,
)
from application.services.rag_indexing_service import RagIndexingService
from application.services.rag_ingestion_service import RagIngestionService
from application.services.rag_retrieval_service import RagRetrievalService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.services.rag_context_builder import build_knowledge_snippets
from domain.value_objects.permissions import Permissions
from domain.value_objects.rag import RagSourceType
from infrastructure.ai.embedding_provider_factory import create_embedding_provider
from infrastructure.database.postgres.session import async_session_factory
from infrastructure.rag.text_extractor import DefaultTextExtractor
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_rag_chunk_repository import PostgresRagChunkRepository
from infrastructure.repositories.postgres_rag_document_repository import (
    PostgresRagDocumentRepository,
)
from infrastructure.storage.local_file_storage import LocalFileStorage

router = APIRouter(prefix="/rag", tags=["rag"])


def _build_ingestion_service(session: AsyncSession) -> RagIngestionService:
    settings = get_settings()
    return RagIngestionService(
        document_repository=PostgresRagDocumentRepository(session),
        file_storage=LocalFileStorage(settings.rag_storage_dir),
        text_extractor=DefaultTextExtractor(),
        audit_log_repository=PostgresAuditLogRepository(session),
        max_upload_size_bytes=settings.rag_max_upload_size_bytes,
    )


def _build_indexing_service(session: AsyncSession) -> RagIndexingService:
    settings = get_settings()
    return RagIndexingService(
        document_repository=PostgresRagDocumentRepository(session),
        chunk_repository=PostgresRagChunkRepository(session),
        embedding_provider=create_embedding_provider(settings),
        file_storage=LocalFileStorage(settings.rag_storage_dir),
        text_extractor=DefaultTextExtractor(),
        audit_log_repository=PostgresAuditLogRepository(session),
        chunk_size_tokens=settings.rag_chunk_size_tokens,
        overlap_ratio=settings.rag_chunk_overlap_ratio,
    )


def _build_retrieval_service(session: AsyncSession) -> RagRetrievalService:
    settings = get_settings()
    return RagRetrievalService(
        chunk_repository=PostgresRagChunkRepository(session),
        embedding_provider=create_embedding_provider(settings),
        audit_log_repository=PostgresAuditLogRepository(session),
        default_top_k=settings.rag_default_top_k,
        vector_weight=settings.rag_vector_weight,
        keyword_weight=settings.rag_keyword_weight,
    )


async def _run_indexing_in_new_session(document_id: uuid.UUID, text: str, actor_id: uuid.UUID) -> None:
    """Background Indexing (docs §6, §29): scheduled via FastAPI
    BackgroundTasks so the upload response returns immediately after the
    document row + original file are persisted, without waiting for
    chunking/embedding. Opens its own DB session because the request-scoped
    session from api/dependencies/database.py is closed by the time this
    runs (it executes after the response has been sent)."""
    async with async_session_factory() as session:
        service = _build_indexing_service(session)
        await service.index_document(document_id, text, actor_id)
        await session.commit()


@router.post("/documents", response_model=ApiResponse[UploadDocumentResponse], status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RAG_UPLOAD))],
    title: Annotated[str, Form()],
    source_type: Annotated[RagSourceType, Form(alias="sourceType")],
    file: Annotated[UploadFile, File()],
    framework_id: Annotated[uuid.UUID | None, Form(alias="frameworkId")] = None,
    language: Annotated[str, Form()] = "en",
    tags: Annotated[str | None, Form()] = None,
    supersedes_document_id: Annotated[uuid.UUID | None, Form(alias="supersedesDocumentId")] = None,
) -> ApiResponse[UploadDocumentResponse]:
    service = _build_ingestion_service(session)
    content = await file.read()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None

    try:
        document, text = await service.upload_document(
            workspace_id=current_user.workspace_id, title=title, source_type=source_type,
            actor_id=current_user.id, framework_id=framework_id, language=language, tags=tag_list,
            file_name=file.filename, content_type=file.content_type, content=content,
            supersedes_document_id=supersedes_document_id,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()

    background_tasks.add_task(_run_indexing_in_new_session, document.id, text, current_user.id)

    return ApiResponse(
        data=UploadDocumentResponse(
            document=RagDocumentResponse.model_validate(document), indexing_scheduled=True
        )
    )


@router.get("/documents", response_model=ApiResponse[RagDocumentListResponse])
async def list_documents(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RAG_READ))],
    source_type: Annotated[RagSourceType | None, Query(alias="sourceType")] = None,
    framework_id: uuid.UUID | None = None,
    keyword: str | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[RagDocumentListResponse]:
    repository = PostgresRagDocumentRepository(session)
    items, total = await repository.list_by_workspace(
        current_user.workspace_id, source_type=source_type, framework_id=framework_id,
        keyword=keyword, page=page, size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=RagDocumentListResponse(
            items=[RagDocumentResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/documents/{document_id}", response_model=ApiResponse[RagDocumentResponse])
async def get_document(
    document_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RAG_READ))],
) -> ApiResponse[RagDocumentResponse]:
    service = _build_ingestion_service(session)
    try:
        document = await service.get_document(current_user.workspace_id, document_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=RagDocumentResponse.model_validate(document))


@router.delete("/documents/{document_id}", response_model=ApiResponse[dict])
async def delete_document(
    document_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RAG_DELETE))],
) -> ApiResponse[dict]:
    service = _build_ingestion_service(session)
    try:
        await service.delete_document(current_user.workspace_id, document_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(document_id), "deleted": True})


@router.post("/documents/{document_id}/reindex", response_model=ApiResponse[ReindexResponse])
async def reindex_document(
    document_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RAG_INDEX))],
) -> ApiResponse[ReindexResponse]:
    """Synchronous (unlike upload's background indexing): re-indexing is an
    explicit, infrequent maintenance action, so returning the finished
    result directly is more useful than a fire-and-forget 202."""
    service = _build_indexing_service(session)
    try:
        document = await service.reindex_document(current_user.workspace_id, document_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=ReindexResponse(document=RagDocumentResponse.model_validate(document)))


@router.post("/search", response_model=ApiResponse[SearchResponse])
async def search(
    payload: SearchRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.RAG_READ))],
) -> ApiResponse[SearchResponse]:
    service = _build_retrieval_service(session)
    chunks, citations = await service.search(
        current_user.workspace_id, payload.query, current_user.id,
        framework_id=payload.framework_id, tags=payload.tags, top_k=payload.top_k,
    )
    await session.commit()
    return ApiResponse(
        data=SearchResponse(
            results=[SearchResultItemResponse.from_chunk(c) for c in chunks],
            citations=[CitationResponse.from_citation(c) for c in citations],
            knowledge_snippets=build_knowledge_snippets(chunks),
        )
    )
