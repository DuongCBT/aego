import uuid

from pydantic import BaseModel, Field

from domain.entities.user import Permission, Role


class PermissionResponse(BaseModel):
    id: uuid.UUID
    code: str
    description: str | None

    @classmethod
    def from_permission(cls, permission: Permission) -> "PermissionResponse":
        return cls(
            id=permission.id, code=permission.code, description=permission.description
        )


class RoleResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    permissions: list[str] = Field(default_factory=list)

    @classmethod
    def from_role(cls, role: Role) -> "RoleResponse":
        return cls(
            id=role.id,
            name=role.name,
            description=role.description,
            permissions=sorted(p.code for p in role.permissions),
        )
