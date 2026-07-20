import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from domain.entities.user import User


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={"example": {"email": "admin@aego.local", "password": "correct-horse-battery-staple"}}
    )


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)

    model_config = ConfigDict(json_schema_extra={"example": {"refresh_token": "eyJhbGciOiJIUzI1NiIs..."}})


class LogoutRequest(BaseModel):
    # Optional: when omitted, every session of the user is revoked.
    refresh_token: str | None = None

    model_config = ConfigDict(json_schema_extra={"example": {"refresh_token": "eyJhbGciOiJIUzI1NiIs..."}})


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "Bearer"

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
                "expires_in": 1800,
                "token_type": "Bearer",
            }
        }
    )


class MeResponse(BaseModel):
    """Current user identity + effective RBAC context. The frontend uses
    permissions to hide/disable UI; the backend remains the security boundary
    (docs/07-security/02-rbac.md)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "workspace_id": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d",
                "username": "jdoe",
                "email": "jdoe@aego.local",
                "full_name": "Jane Doe",
                "status": "ACTIVE",
                "last_login": "2026-07-13T08:15:00Z",
                "roles": ["Compliance Officer"],
                "permissions": ["policy.read", "compliance.read"],
            }
        }
    )

    id: uuid.UUID
    workspace_id: uuid.UUID
    username: str
    email: str
    full_name: str
    status: str
    last_login: datetime | None
    roles: list[str]
    permissions: list[str]

    @classmethod
    def from_user(cls, user: User) -> "MeResponse":
        return cls(
            id=user.id,
            workspace_id=user.workspace_id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            status=user.status.value,
            last_login=user.last_login,
            roles=user.role_names(),
            permissions=sorted(user.permission_codes()),
        )
