"""Permission (docs bullet): who may DOWNLOAD a FileAsset's content. Listing
metadata is gated purely by the coarse file.read RBAC permission at the API
layer; this pure function decides the finer-grained per-file question that
RBAC alone can't express."""

import uuid

from domain.entities.file import FileAsset, FilePermissionGrant
from domain.value_objects.file import FilePrincipalType


def can_download(
    file: FileAsset,
    *,
    user_id: uuid.UUID,
    role_ids: set[uuid.UUID],
    grants: list[FilePermissionGrant],
) -> bool:
    if file.created_by == user_id:
        return True
    if file.is_shared:
        return True
    return any(_grant_matches(grant, user_id, role_ids) for grant in grants)


def _grant_matches(grant: FilePermissionGrant, user_id: uuid.UUID, role_ids: set[uuid.UUID]) -> bool:
    if grant.principal_type == FilePrincipalType.USER:
        return grant.principal_id == user_id
    return grant.principal_id in role_ids
