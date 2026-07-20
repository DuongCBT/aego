import uuid

from domain.entities.audit_log import AuditLog
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.file_version_repository import FileVersionRepository
from domain.repositories.ocr_provider import OcrProvider
from domain.repositories.virus_scanner import VirusScanner


class FileProcessingService:
    """Virus Scan + OCR (docs §17 'Virus scanned'; OCR bullet). Runs as a
    background task after upload (see api/routers/files.py), same pattern as
    RagIndexingService. OCR only runs when the scan result is CLEAN -
    extracting text from a file flagged INFECTED serves no purpose and
    needlessly processes untrusted content further."""

    def __init__(
        self,
        version_repository: FileVersionRepository,
        virus_scanner: VirusScanner,
        ocr_provider: OcrProvider,
        audit_log_repository: AuditLogRepository,
        *,
        ocr_enabled: bool,
    ) -> None:
        self._versions = version_repository
        self._scanner = virus_scanner
        self._ocr = ocr_provider
        self._audit_logs = audit_log_repository
        self._ocr_enabled = ocr_enabled

    async def process(self, version_id: uuid.UUID, content: bytes, actor_id: uuid.UUID) -> None:
        version = await self._versions.get_by_id(version_id)
        if version is None:
            return  # deleted before the background task ran

        scan_result = await self._scanner.scan(content)
        if scan_result.is_clean:
            version.mark_clean(scan_result.engine)
        else:
            version.mark_infected(scan_result.engine, scan_result.signature or "unknown")
        await self._versions.update(version)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "FileVersion", version.id,
                "FILE_SCAN_CLEAN" if scan_result.is_clean else "FILE_SCAN_INFECTED",
                {"engine": scan_result.engine},
            )
        )

        if not scan_result.is_clean or not self._ocr_enabled:
            return
        if not self._ocr.supports(content_type=version.content_type, file_name=version.original_file_name):
            return

        version.start_ocr()
        await self._versions.update(version)
        try:
            result = await self._ocr.extract_text(
                file_name=version.original_file_name, content_type=version.content_type, content=content
            )
        except Exception as exc:  # OCR engines fail in many ways (missing binary, corrupt image, ...)
            version.fail_ocr("unknown", str(exc))
            await self._versions.update(version)
            await self._audit_logs.add(
                AuditLog.record(actor_id, "FileVersion", version.id, "FILE_OCR_FAILED", {"error": str(exc)})
            )
            return

        version.complete_ocr(result.engine, result.text)
        await self._versions.update(version)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "FileVersion", version.id, "FILE_OCR_COMPLETED",
                {"engine": result.engine, "textLength": len(result.text)},
            )
        )
