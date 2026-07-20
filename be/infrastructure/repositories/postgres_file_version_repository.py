import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.file import FileVersion
from domain.repositories.file_version_repository import FileVersionRepository
from domain.value_objects.file import FileOcrStatus, FileScanStatus
from infrastructure.database.postgres.models.file import FileVersionModel


class PostgresFileVersionRepository(FileVersionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, version_id: uuid.UUID) -> FileVersion | None:
        model = await self._session.get(FileVersionModel, version_id)
        return _to_entity(model) if model else None

    async def list_by_file(self, file_id: uuid.UUID) -> list[FileVersion]:
        stmt = (
            select(FileVersionModel)
            .where(FileVersionModel.file_id == file_id)
            .order_by(FileVersionModel.version_number.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def add(self, version: FileVersion) -> None:
        self._session.add(
            FileVersionModel(
                id=version.id, file_id=version.file_id, version_number=version.version_number,
                storage_path=version.storage_path, original_file_name=version.original_file_name,
                content_type=version.content_type, size_bytes=version.size_bytes,
                checksum_sha256=version.checksum_sha256, scan_status=version.scan_status.value,
                scan_engine=version.scan_engine, scan_error=version.scan_error,
                scanned_at=version.scanned_at, ocr_status=version.ocr_status.value,
                ocr_engine=version.ocr_engine, ocr_text=version.ocr_text, ocr_error=version.ocr_error,
                created_by=version.created_by,
            )
        )
        await self._session.flush()

    async def update(self, version: FileVersion) -> None:
        model = await self._session.get(FileVersionModel, version.id)
        if model is None:
            return
        model.scan_status = version.scan_status.value
        model.scan_engine = version.scan_engine
        model.scan_error = version.scan_error
        model.scanned_at = version.scanned_at
        model.ocr_status = version.ocr_status.value
        model.ocr_engine = version.ocr_engine
        model.ocr_text = version.ocr_text
        model.ocr_error = version.ocr_error
        await self._session.flush()


def _to_entity(model: FileVersionModel) -> FileVersion:
    return FileVersion(
        id=model.id, file_id=model.file_id, version_number=model.version_number,
        storage_path=model.storage_path, original_file_name=model.original_file_name,
        content_type=model.content_type, size_bytes=model.size_bytes,
        checksum_sha256=model.checksum_sha256, scan_status=FileScanStatus(model.scan_status),
        scan_engine=model.scan_engine, scan_error=model.scan_error, scanned_at=model.scanned_at,
        ocr_status=FileOcrStatus(model.ocr_status), ocr_engine=model.ocr_engine,
        ocr_text=model.ocr_text, ocr_error=model.ocr_error, created_at=model.created_at,
        created_by=model.created_by,
    )
