import uuid

import pytest

from application.services.file_processing_service import FileProcessingService
from domain.entities.file import FileVersion
from domain.exceptions.errors import FileOcrEngineUnavailableError
from domain.value_objects.file import FileOcrStatus, FileScanStatus
from tests.fakes import FakeAuditLogRepository, FakeFileVersionRepository, FakeOcrProvider, FakeVirusScanner

ACTOR_ID = uuid.uuid4()


def _version() -> FileVersion:
    return FileVersion.create(
        uuid.uuid4(), 1, "path/to/file", "report.pdf", "application/pdf", 100, "abc123", ACTOR_ID,
    )


@pytest.fixture
def repo_and_audit():
    versions = FakeFileVersionRepository()
    audit = FakeAuditLogRepository()
    return versions, audit


async def test_clean_scan_runs_ocr_and_completes(repo_and_audit):
    versions, audit = repo_and_audit
    version = _version()
    await versions.add(version)
    scanner = FakeVirusScanner(is_clean=True)
    ocr = FakeOcrProvider(supports_all=True, text="Extracted policy text.")
    service = FileProcessingService(versions, scanner, ocr, audit, ocr_enabled=True)

    await service.process(version.id, b"file bytes", ACTOR_ID)

    refreshed = await versions.get_by_id(version.id)
    assert refreshed.scan_status == FileScanStatus.CLEAN
    assert refreshed.ocr_status == FileOcrStatus.COMPLETED
    assert refreshed.ocr_text == "Extracted policy text."
    assert "FILE_SCAN_CLEAN" in audit.actions()
    assert "FILE_OCR_COMPLETED" in audit.actions()


async def test_infected_scan_skips_ocr_entirely(repo_and_audit):
    versions, audit = repo_and_audit
    version = _version()
    await versions.add(version)
    scanner = FakeVirusScanner(is_clean=False, signature="EICAR-Test-File")
    ocr = FakeOcrProvider(supports_all=True)
    service = FileProcessingService(versions, scanner, ocr, audit, ocr_enabled=True)

    await service.process(version.id, b"eicar-ish bytes", ACTOR_ID)

    refreshed = await versions.get_by_id(version.id)
    assert refreshed.scan_status == FileScanStatus.INFECTED
    assert refreshed.scan_error == "EICAR-Test-File"
    assert refreshed.ocr_status == FileOcrStatus.NOT_APPLICABLE  # never touched
    assert "FILE_SCAN_INFECTED" in audit.actions()
    assert "FILE_OCR_COMPLETED" not in audit.actions()


async def test_unsupported_file_type_leaves_ocr_not_applicable(repo_and_audit):
    versions, audit = repo_and_audit
    version = _version()
    await versions.add(version)
    scanner = FakeVirusScanner(is_clean=True)
    ocr = FakeOcrProvider(supports_all=False)
    service = FileProcessingService(versions, scanner, ocr, audit, ocr_enabled=True)

    await service.process(version.id, b"file bytes", ACTOR_ID)

    refreshed = await versions.get_by_id(version.id)
    assert refreshed.ocr_status == FileOcrStatus.NOT_APPLICABLE


async def test_ocr_disabled_by_settings_skips_ocr(repo_and_audit):
    versions, audit = repo_and_audit
    version = _version()
    await versions.add(version)
    scanner = FakeVirusScanner(is_clean=True)
    ocr = FakeOcrProvider(supports_all=True)
    service = FileProcessingService(versions, scanner, ocr, audit, ocr_enabled=False)

    await service.process(version.id, b"file bytes", ACTOR_ID)

    refreshed = await versions.get_by_id(version.id)
    assert refreshed.ocr_status == FileOcrStatus.NOT_APPLICABLE


async def test_ocr_engine_failure_marks_ocr_failed_without_crashing(repo_and_audit):
    versions, audit = repo_and_audit
    version = _version()
    await versions.add(version)
    scanner = FakeVirusScanner(is_clean=True)
    ocr = FakeOcrProvider(
        supports_all=True,
        error_factory=lambda: FileOcrEngineUnavailableError("Tesseract binary not found"),
    )
    service = FileProcessingService(versions, scanner, ocr, audit, ocr_enabled=True)

    await service.process(version.id, b"file bytes", ACTOR_ID)

    refreshed = await versions.get_by_id(version.id)
    assert refreshed.scan_status == FileScanStatus.CLEAN
    assert refreshed.ocr_status == FileOcrStatus.FAILED
    assert "Tesseract" in refreshed.ocr_error
    assert "FILE_OCR_FAILED" in audit.actions()


async def test_processing_a_deleted_version_is_a_noop(repo_and_audit):
    versions, audit = repo_and_audit
    scanner = FakeVirusScanner(is_clean=True)
    ocr = FakeOcrProvider()
    service = FileProcessingService(versions, scanner, ocr, audit, ocr_enabled=True)

    await service.process(uuid.uuid4(), b"bytes", ACTOR_ID)

    assert audit.actions() == []
