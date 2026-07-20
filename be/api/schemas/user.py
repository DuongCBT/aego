import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from domain.entities.user import User


class CreateUserRequest(BaseModel):
    username: str = Field(max_length=150, pattern=r"^[a-zA-Z0-9._-]+$")
    email: EmailStr
    full_name: str = Field(max_length=255, min_length=1)
    # min 12 chars per docs/02-requirements/02-non-functional-requirements.md
    password: str = Field(min_length=12)
    department_id: uuid.UUID | None = None
    role_ids: list[uuid.UUID] = Field(default_factory=list)


class UpdateUserRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=255, min_length=1)
    department_id: uuid.UUID | None = None
    # Distinguishes "not sent" from "sent as null" (unassign department).
    model_config = {"extra": "forbid"}


class AssignRoleRequest(BaseModel):
    role_id: uuid.UUID


class UserResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    username: str
    email: str
    full_name: str
    status: str
    department_id: uuid.UUID | None
    last_login: datetime | None
    created_at: datetime
    updated_at: datetime
    roles: list[str] = Field(default_factory=list)

    @classmethod
    def from_user(cls, user: User) -> "UserResponse":
        # Built explicitly (not via from_attributes/model_validate) because
        # User.role_names is a *method*, not an attribute - auto-mapping
        # would hand pydantic the bound method instead of calling it.
        return cls(
            id=user.id,
            workspace_id=user.workspace_id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            status=user.status.value,
            department_id=user.department_id,
            last_login=user.last_login,
            created_at=user.created_at,
            updated_at=user.updated_at,
            roles=user.role_names(),
        )


class UserListResponse(BaseModel):
    items: list[UserResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int
