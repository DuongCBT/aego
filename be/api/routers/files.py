import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.dependencies.rate_limit import rate_limit
from api.schemas.common import ApiResponse
from api.schemas.file import (
    FileListResponse,
    FilePermissionGrantResponse,
    FileResponse,
    FileVersionDetailResponse,
    FileVersionResponse,
    GrantPermissionRequest,
    UpdateFileMetadataRequest,
    UploadFileResponse,
)
from application.services.file_download_service import FileDownloadService
from application.services.file_permission_service import FilePermissionService
from application.services.file_processing_service import FileProcessingService
from application.services.file_upload_service import FileUploadService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    EntityNotFoundError,
    PermissionDeniedError,
)
from domain.value_objects.file import FileCategory, FilePrincipalType
from domain.value_objects.permissions import Permissions
from infrastructure.database.postgres.session import async_session_factory
from infrastructure.ocr.composite_ocr_provider import CompositeOcrProvider
from infrastructure.ocr.tesseract_ocr_provider import TesseractOcrProvider
from infrastructure.ocr.text_extraction_ocr_provider import TextExtractionOcrProvider
from infrastructure.rag.text_extractor import DefaultTextExtractor
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_file_permission_repository import (
    PostgresFilePermissionRepository,
)
from infrastructure.repositories.postgres_file_repository import PostgresFileRepository
from infrastructure.repositories.postgres_file_version_repository import (
    PostgresFileVersionRepository,
)
from infrastructure.security.heuristic_virus_scanner import HeuristicVirusScanner
from infrastructure.storage.local_file_storage import LocalFileStorage

router = APIRouter(prefix="/files", tags=["files"])

# Stricter throttle for uploads specifically (docs/07-security/01-security-
# model.md §23 'File uploads'), on top of RateLimitMiddleware's general cap.
_upload_rate_limited = [
    Depends(rate_limit("file_upload", limit=get_settings().rate_limit_upload_per_minute, window_seconds=60))
]


def _build_upload_service(session: AsyncSession) -> FileUploadService:
    settings = get_settings()
    return FileUploadService(
        file_repository=PostgresFileRepository(session),
        version_repository=PostgresFileVersionRepository(session),
        file_storage=LocalFileStorage(settings.file_storage_dir),
        audit_log_repository=PostgresAuditLogRepository(session),
        max_size_bytes=settings.file_max_size_bytes,
        blocked_extensions=frozenset(
            ext.strip().lower() for ext in settings.file_blocked_extensions.split(",") if ext.strip()
        ),
    )


def _build_processing_service(session: AsyncSession) -> FileProcessingService:
    settings = get_settings()
    ocr_provider = CompositeOcrProvider([TextExtractionOcrProvider(DefaultTextExtractor()), TesseractOcrProvider()])
    return FileProcessingService(
        version_repository=PostgresFileVersionRepository(session),
        virus_scanner=HeuristicVirusScanner(),
        ocr_provider=ocr_provider,
        audit_log_repository=PostgresAuditLogRepository(session),
        ocr_enabled=settings.ocr_enabled,
    )


def _build_download_service(session: AsyncSession) -> FileDownloadService:
    settings = get_settings()
    return FileDownloadService(
        file_repository=PostgresFileRepository(session),
        version_repository=PostgresFileVersionRepository(session),
        permission_repository=PostgresFilePermissionRepository(session),
        file_storage=LocalFileStorage(settings.file_storage_dir),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


def _build_permission_service(session: AsyncSession) -> FilePermissionService:
    return FilePermissionService(
        file_repository=PostgresFileRepository(session),
        permission_repository=PostgresFilePermissionRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


async def _run_processing_in_new_session(version_id: uuid.UUID, content: bytes, actor_id: uuid.UUID) -> None:
    """Background Virus Scan + OCR (mirrors api/routers/rag.py's indexing
    task): the upload response returns before scanning/OCR complete, so the
    file stays undownloadable (scan_status=PENDING) until this finishes."""
    async with async_session_factory() as session:
        service = _build_processing_service(session)
        await service.process(version_id, content, actor_id)
        await session.commit()


@router.post(
    "", response_model=ApiResponse[UploadFileResponse], status_code=status.HTTP_201_CREATED,
    dependencies=_upload_rate_limited,
)
async def upload_file(
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_UPLOAD))],
    file: Annotated[UploadFile, File()],
    category: Annotated[FileCategory, Form()] = FileCategory.OTHER,
    is_shared: Annotated[bool, Form(alias="isShared")] = True,
    tags: Annotated[str | None, Form()] = None,
) -> ApiResponse[UploadFileResponse]:
    service = _build_upload_service(session)
    content = await file.read()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None

    try:
        file_asset, version = await service.upload_file(
            workspace_id=current_user.workspace_id, file_name=file.filename or "unnamed",
            category=category, actor_id=current_user.id, content=content,
            content_type=file.content_type, is_shared=is_shared, tags=tag_list,
        )
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()

    background_tasks.add_task(_run_processing_in_new_session, version.id, content, current_user.id)

    return ApiResponse(
        data=UploadFileResponse(
            file=FileResponse.model_validate(file_asset),
            version=FileVersionResponse.from_entity(version),
            processing_scheduled=True,
        )
    )


@router.get("", response_model=ApiResponse[FileListResponse])
async def list_files(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_READ))],
    category: FileCategory | None = None,
    keyword: str | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[FileListResponse]:
    repository = PostgresFileRepository(session)
    items, total = await repository.list_by_workspace(
        current_user.workspace_id, category=category, keyword=keyword, page=page, size=size
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=FileListResponse(
            items=[FileResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/{file_id}", response_model=ApiResponse[FileResponse])
async def get_file(
    file_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_READ))],
) -> ApiResponse[FileResponse]:
    service = _build_upload_service(session)
    try:
        file_asset = await service.get_file(current_user.workspace_id, file_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=FileResponse.model_validate(file_asset))


@router.patch("/{file_id}", response_model=ApiResponse[FileResponse])
async def update_file_metadata(
    file_id: uuid.UUID,
    payload: UpdateFileMetadataRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_UPLOAD))],
) -> ApiResponse[FileResponse]:
    service = _build_upload_service(session)
    try:
        file_asset = await service.update_metadata(
            current_user.workspace_id, file_id, current_user.id, tags=payload.tags, metadata=payload.metadata
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=FileResponse.model_validate(file_asset))


@router.delete("/{file_id}", response_model=ApiResponse[dict])
async def delete_file(
    file_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_DELETE))],
) -> ApiResponse[dict]:
    service = _build_upload_service(session)
    try:
        await service.delete_file(current_user.workspace_id, file_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(file_id), "deleted": True})


@router.post(
    "/{file_id}/versions", response_model=ApiResponse[UploadFileResponse], status_code=status.HTTP_201_CREATED,
    dependencies=_upload_rate_limited,
)
async def upload_new_version(
    file_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_UPLOAD))],
    file: Annotated[UploadFile, File()],
) -> ApiResponse[UploadFileResponse]:
    service = _build_upload_service(session)
    content = await file.read()
    try:
        file_asset, version = await service.upload_new_version(
            current_user.workspace_id, file_id, current_user.id,
            content=content, content_type=file.content_type, file_name=file.filename,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()

    background_tasks.add_task(_run_processing_in_new_session, version.id, content, current_user.id)

    return ApiResponse(
        data=UploadFileResponse(
            file=FileResponse.model_validate(file_asset),
            version=FileVersionResponse.from_entity(version),
            processing_scheduled=True,
        )
    )


@router.get("/{file_id}/versions", response_model=ApiResponse[list[FileVersionResponse]])
async def list_versions(
    file_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_READ))],
) -> ApiResponse[list[FileVersionResponse]]:
    service = _build_upload_service(session)
    try:
        versions = await service.list_versions(current_user.workspace_id, file_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=[FileVersionResponse.from_entity(v) for v in versions])


@router.get("/{file_id}/versions/{version_id}", response_model=ApiResponse[FileVersionDetailResponse])
async def get_version_detail(
    file_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_READ))],
) -> ApiResponse[FileVersionDetailResponse]:
    upload_service = _build_upload_service(session)
    try:
        versions = await upload_service.list_versions(current_user.workspace_id, file_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    version = next((v for v in versions if v.id == version_id), None)
    if version is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="FileVersion not found")
    return ApiResponse(data=FileVersionDetailResponse.from_entity_with_text(version))


@router.get(
    "/{file_id}/download",
    responses={
        200: {
            "description": "The raw file content of the current version, streamed with its original "
            "Content-Type (or application/octet-stream if unknown) and a "
            "'Content-Disposition: attachment' header carrying the original file name.",
            "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
async def download_file(
    file_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_DOWNLOAD))],
) -> Response:
    service = _build_download_service(session)
    role_ids = {role.id for role in current_user.roles}
    try:
        file_asset, version, content = await service.download(
            current_user.workspace_id, file_id, current_user.id, role_ids, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()

    return Response(
        content=content,
        media_type=version.content_type or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{file_asset.file_name}"'},
    )


@router.get("/{file_id}/permissions", response_model=ApiResponse[list[FilePermissionGrantResponse]])
async def list_permissions(
    file_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_SHARE))],
) -> ApiResponse[list[FilePermissionGrantResponse]]:
    service = _build_permission_service(session)
    try:
        grants = await service.list_grants(current_user.workspace_id, file_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=[FilePermissionGrantResponse.from_entity(g) for g in grants])


@router.post(
    "/{file_id}/permissions",
    response_model=ApiResponse[FilePermissionGrantResponse],
    status_code=status.HTTP_201_CREATED,
)
async def grant_permission(
    file_id: uuid.UUID,
    payload: GrantPermissionRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_SHARE))],
) -> ApiResponse[FilePermissionGrantResponse]:
    service = _build_permission_service(session)
    try:
        grant = await service.grant(
            current_user.workspace_id, file_id, payload.principal_type, payload.principal_id,
            payload.access_level, current_user.id,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=FilePermissionGrantResponse.from_entity(grant))


@router.delete("/{file_id}/permissions/{principal_type}/{principal_id}", response_model=ApiResponse[dict])
async def revoke_permission(
    file_id: uuid.UUID,
    principal_type: FilePrincipalType,
    principal_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.FILE_SHARE))],
) -> ApiResponse[dict]:
    service = _build_permission_service(session)
    try:
        await service.revoke(current_user.workspace_id, file_id, principal_type, principal_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"revoked": True})
