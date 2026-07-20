import uuid

import pytest

from application.services.file_upload_service import FileUploadService
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.file import FileCategory
from tests.fakes import FakeAuditLogRepository, FakeFileRepository, FakeFileVersionRepository, FakeFileStorage

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    files = FakeFileRepository()
    versions = FakeFileVersionRepository()
    storage = FakeFileStorage()
    audit = FakeAuditLogRepository()
    service = FileUploadService(
        files, versions, storage, audit, max_size_bytes=1024,
        blocked_extensions=frozenset({"exe", "bat"}),
    )
    return service, files, versions, storage, audit


async def test_upload_creates_file_and_first_version(service_ctx):
    service, files, versions, storage, audit = service_ctx

    file, version = await service.upload_file(
        workspace_id=WORKSPACE_ID, file_name="policy.pdf", category=FileCategory.ATTACHMENT,
        actor_id=ACTOR_ID, content=b"pdf bytes here", content_type="application/pdf",
    )

    assert file.current_version_id == version.id
    assert version.version_number == 1
    assert version.checksum_sha256
    assert version.storage_path in storage.saved
    assert "FILE_UPLOADED" in audit.actions()


async def test_upload_rejects_blocked_extension(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(BusinessRuleViolationError):
        await service.upload_file(
            workspace_id=WORKSPACE_ID, file_name="malware.exe", category=FileCategory.OTHER,
            actor_id=ACTOR_ID, content=b"x", content_type="application/octet-stream",
        )


async def test_upload_rejects_oversized_file(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(BusinessRuleViolationError):
        await service.upload_file(
            workspace_id=WORKSPACE_ID, file_name="big.pdf", category=FileCategory.OTHER,
            actor_id=ACTOR_ID, content=b"x" * 2000, content_type="application/pdf",
        )


async def test_upload_new_version_increments_version_number(service_ctx):
    service, files, versions, _storage, audit = service_ctx
    file, _v1 = await service.upload_file(
        workspace_id=WORKSPACE_ID, file_name="policy.pdf", category=FileCategory.ATTACHMENT,
        actor_id=ACTOR_ID, content=b"v1 content", content_type="application/pdf",
    )

    _file, v2 = await service.upload_new_version(
        WORKSPACE_ID, file.id, ACTOR_ID, content=b"v2 content", content_type="application/pdf",
    )

    assert v2.version_number == 2
    refreshed = files.raw_get(file.id)
    assert refreshed.current_version_id == v2.id
    assert "FILE_VERSION_UPLOADED" in audit.actions()

    all_versions = await versions.list_by_file(file.id)
    assert len(all_versions) == 2


async def test_upload_new_version_for_unknown_file_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.upload_new_version(
            WORKSPACE_ID, uuid.uuid4(), ACTOR_ID, content=b"x", content_type="text/plain",
        )


async def test_upload_new_version_from_another_workspace_raises(service_ctx):
    service, *_ = service_ctx
    file, _v1 = await service.upload_file(
        workspace_id=WORKSPACE_ID, file_name="policy.pdf", category=FileCategory.ATTACHMENT,
        actor_id=ACTOR_ID, content=b"v1", content_type="application/pdf",
    )
    with pytest.raises(EntityNotFoundError):
        await service.upload_new_version(
            uuid.uuid4(), file.id, ACTOR_ID, content=b"v2", content_type="application/pdf",
        )


async def test_update_metadata(service_ctx):
    service, files, *_ = service_ctx
    file, _v1 = await service.upload_file(
        workspace_id=WORKSPACE_ID, file_name="policy.pdf", category=FileCategory.ATTACHMENT,
        actor_id=ACTOR_ID, content=b"v1", content_type="application/pdf",
    )

    updated = await service.update_metadata(
        WORKSPACE_ID, file.id, ACTOR_ID, tags=["important"], metadata={"reviewed": True}
    )

    assert updated.tags == ["important"]
    assert updated.metadata == {"reviewed": True}


async def test_delete_file_soft_deletes(service_ctx):
    service, files, *_ = service_ctx
    file, _v1 = await service.upload_file(
        workspace_id=WORKSPACE_ID, file_name="policy.pdf", category=FileCategory.ATTACHMENT,
        actor_id=ACTOR_ID, content=b"v1", content_type="application/pdf",
    )

    await service.delete_file(WORKSPACE_ID, file.id, ACTOR_ID)

    assert files.raw_get(file.id).is_deleted()
    with pytest.raises(EntityNotFoundError):
        await service.get_file(WORKSPACE_ID, file.id)


async def test_list_versions_newest_first(service_ctx):
    service, *_ = service_ctx
    file, _v1 = await service.upload_file(
        workspace_id=WORKSPACE_ID, file_name="policy.pdf", category=FileCategory.ATTACHMENT,
        actor_id=ACTOR_ID, content=b"v1", content_type="application/pdf",
    )
    await service.upload_new_version(WORKSPACE_ID, file.id, ACTOR_ID, content=b"v2", content_type="application/pdf")

    versions = await service.list_versions(WORKSPACE_ID, file.id)

    assert [v.version_number for v in versions] == [2, 1]
