import uuid

import pytest

from application.services.file_permission_service import FilePermissionService
from domain.entities.file import FileAsset
from domain.exceptions.errors import EntityNotFoundError
from domain.value_objects.file import FileAccessLevel, FileCategory, FilePrincipalType
from tests.fakes import FakeAuditLogRepository, FakeFilePermissionRepository, FakeFileRepository

WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()
GRANTEE_ID = uuid.uuid4()


@pytest.fixture
async def service_ctx():
    files = FakeFileRepository()
    permissions = FakeFilePermissionRepository()
    audit = FakeAuditLogRepository()
    service = FilePermissionService(files, permissions, audit)

    file = FileAsset.create(WORKSPACE_ID, "secret.pdf", FileCategory.ATTACHMENT, is_shared=False, created_by=OWNER_ID)
    await files.add(file)
    return service, files, permissions, audit, file


async def test_grant_creates_a_read_grant(service_ctx):
    service, _files, permissions, audit, file = service_ctx

    grant = await service.grant(
        WORKSPACE_ID, file.id, FilePrincipalType.USER, GRANTEE_ID, FileAccessLevel.READ, OWNER_ID
    )

    assert grant.principal_id == GRANTEE_ID
    stored = await permissions.list_by_file(file.id)
    assert len(stored) == 1
    assert "FILE_PERMISSION_GRANTED" in audit.actions()


async def test_grant_for_unknown_file_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.grant(
            WORKSPACE_ID, uuid.uuid4(), FilePrincipalType.USER, GRANTEE_ID, FileAccessLevel.READ, OWNER_ID
        )


async def test_revoke_removes_the_grant(service_ctx):
    service, _files, permissions, audit, file = service_ctx
    await service.grant(WORKSPACE_ID, file.id, FilePrincipalType.USER, GRANTEE_ID, FileAccessLevel.READ, OWNER_ID)

    await service.revoke(WORKSPACE_ID, file.id, FilePrincipalType.USER, GRANTEE_ID, OWNER_ID)

    assert await permissions.list_by_file(file.id) == []
    assert "FILE_PERMISSION_REVOKED" in audit.actions()


async def test_list_grants_scoped_to_file(service_ctx):
    service, files, permissions, _audit, file = service_ctx
    other_file = FileAsset.create(WORKSPACE_ID, "other.pdf", FileCategory.OTHER, created_by=OWNER_ID)
    await files.add(other_file)
    await service.grant(WORKSPACE_ID, file.id, FilePrincipalType.USER, GRANTEE_ID, FileAccessLevel.READ, OWNER_ID)
    await service.grant(WORKSPACE_ID, other_file.id, FilePrincipalType.USER, GRANTEE_ID, FileAccessLevel.WRITE, OWNER_ID)

    grants = await service.list_grants(WORKSPACE_ID, file.id)

    assert len(grants) == 1
    assert grants[0].access_level == FileAccessLevel.READ


async def test_operations_on_file_from_another_workspace_raise(service_ctx):
    service, _files, _permissions, _audit, file = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.list_grants(uuid.uuid4(), file.id)
