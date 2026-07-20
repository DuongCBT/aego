import uuid

import pytest

from application.services.file_download_service import FileDownloadService
from domain.entities.file import FileAsset, FileVersion
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError, PermissionDeniedError
from domain.value_objects.file import FileCategory
from tests.fakes import (
    FakeAuditLogRepository,
    FakeFilePermissionRepository,
    FakeFileRepository,
    FakeFileStorage,
    FakeFileVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()
OTHER_USER_ID = uuid.uuid4()


async def _seed(files, versions, storage, *, is_shared, scan_clean):
    file = FileAsset.create(WORKSPACE_ID, "report.pdf", FileCategory.ATTACHMENT, is_shared=is_shared, created_by=OWNER_ID)
    await files.add(file)
    stored = await storage.save(workspace_id=str(WORKSPACE_ID), file_name="report.pdf", content=b"report bytes")
    version = FileVersion.create(file.id, 1, stored.storage_path, "report.pdf", "application/pdf", stored.size_bytes, "checksum", OWNER_ID)
    if scan_clean:
        version.mark_clean("fake-scanner")
    await versions.add(version)
    file.set_current_version(version.id, OWNER_ID)
    await files.update(file)
    return file, version


@pytest.fixture
def service_ctx():
    files = FakeFileRepository()
    versions = FakeFileVersionRepository()
    permissions = FakeFilePermissionRepository()
    storage = FakeFileStorage()
    audit = FakeAuditLogRepository()
    service = FileDownloadService(files, versions, permissions, storage, audit)
    return service, files, versions, permissions, storage, audit


async def test_owner_can_download_clean_file(service_ctx):
    service, files, versions, _permissions, storage, audit = service_ctx
    file, version = await _seed(files, versions, storage, is_shared=False, scan_clean=True)

    result_file, result_version, content = await service.download(
        WORKSPACE_ID, file.id, OWNER_ID, set(), OWNER_ID
    )

    assert content == b"report bytes"
    assert result_version.id == version.id
    assert "FILE_DOWNLOADED" in audit.actions()


async def test_shared_file_downloadable_by_other_workspace_member(service_ctx):
    service, files, versions, _permissions, storage, _audit = service_ctx
    file, _version = await _seed(files, versions, storage, is_shared=True, scan_clean=True)

    _f, _v, content = await service.download(WORKSPACE_ID, file.id, OTHER_USER_ID, set(), OTHER_USER_ID)
    assert content == b"report bytes"


async def test_unshared_file_blocked_for_non_owner(service_ctx):
    service, files, versions, _permissions, storage, _audit = service_ctx
    file, _version = await _seed(files, versions, storage, is_shared=False, scan_clean=True)

    with pytest.raises(PermissionDeniedError):
        await service.download(WORKSPACE_ID, file.id, OTHER_USER_ID, set(), OTHER_USER_ID)


async def test_infected_file_blocked_even_for_owner(service_ctx):
    service, files, versions, _permissions, storage, _audit = service_ctx
    file, _version = await _seed(files, versions, storage, is_shared=True, scan_clean=False)

    with pytest.raises(BusinessRuleViolationError):
        await service.download(WORKSPACE_ID, file.id, OWNER_ID, set(), OWNER_ID)


async def test_download_unknown_file_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.download(WORKSPACE_ID, uuid.uuid4(), OWNER_ID, set(), OWNER_ID)


async def test_download_from_another_workspace_raises(service_ctx):
    service, files, versions, _permissions, storage, _audit = service_ctx
    file, _version = await _seed(files, versions, storage, is_shared=True, scan_clean=True)

    with pytest.raises(EntityNotFoundError):
        await service.download(uuid.uuid4(), file.id, OWNER_ID, set(), OWNER_ID)
