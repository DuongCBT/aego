import uuid
from datetime import datetime, timezone

from domain.entities.file import FileAsset, FilePermissionGrant
from domain.services.file_access import can_download
from domain.value_objects.file import FileAccessLevel, FileCategory, FilePrincipalType

_NOW = datetime.now(timezone.utc)
OWNER_ID = uuid.uuid4()
OTHER_USER_ID = uuid.uuid4()
ROLE_ID = uuid.uuid4()
WORKSPACE_ID = uuid.uuid4()


def _file(*, is_shared: bool) -> FileAsset:
    return FileAsset.create(
        WORKSPACE_ID, "report.pdf", FileCategory.ATTACHMENT, is_shared=is_shared, created_by=OWNER_ID,
    )


def test_owner_can_always_download():
    file = _file(is_shared=False)
    assert can_download(file, user_id=OWNER_ID, role_ids=set(), grants=[]) is True


def test_shared_file_downloadable_by_any_workspace_member():
    file = _file(is_shared=True)
    assert can_download(file, user_id=OTHER_USER_ID, role_ids=set(), grants=[]) is True


def test_unshared_file_blocked_without_a_grant():
    file = _file(is_shared=False)
    assert can_download(file, user_id=OTHER_USER_ID, role_ids=set(), grants=[]) is False


def test_unshared_file_downloadable_with_a_user_grant():
    file = _file(is_shared=False)
    grant = FilePermissionGrant.grant(
        file.id, FilePrincipalType.USER, OTHER_USER_ID, FileAccessLevel.READ, OWNER_ID
    )
    assert can_download(file, user_id=OTHER_USER_ID, role_ids=set(), grants=[grant]) is True


def test_unshared_file_downloadable_via_role_grant():
    file = _file(is_shared=False)
    grant = FilePermissionGrant.grant(
        file.id, FilePrincipalType.ROLE, ROLE_ID, FileAccessLevel.READ, OWNER_ID
    )
    assert can_download(file, user_id=OTHER_USER_ID, role_ids={ROLE_ID}, grants=[grant]) is True


def test_grant_for_a_different_user_does_not_leak_access():
    file = _file(is_shared=False)
    grant = FilePermissionGrant.grant(
        file.id, FilePrincipalType.USER, uuid.uuid4(), FileAccessLevel.READ, OWNER_ID
    )
    assert can_download(file, user_id=OTHER_USER_ID, role_ids=set(), grants=[grant]) is False


def test_grant_for_a_role_the_user_does_not_have_does_not_grant_access():
    file = _file(is_shared=False)
    grant = FilePermissionGrant.grant(
        file.id, FilePrincipalType.ROLE, ROLE_ID, FileAccessLevel.READ, OWNER_ID
    )
    assert can_download(file, user_id=OTHER_USER_ID, role_ids={uuid.uuid4()}, grants=[grant]) is False
