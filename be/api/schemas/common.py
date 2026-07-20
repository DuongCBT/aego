from datetime import datetime, timezone
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ErrorDetail(BaseModel):
    """Matches CLAUDE.md's mandated error shape exactly:
    {"code": "...", "message": "...", "details": []}. `details` is empty for
    most domain errors (the message alone is enough) and populated for
    errors that carry structured sub-issues - graph validation failures
    (one entry per issue), missing template variables, and 422 Pydantic
    validation errors (one entry per invalid field) - see
    app/factory.py's exception handlers."""

    code: str
    message: str
    details: list[Any] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "code": "EntityNotFoundError",
                "message": "Policy not found: 3f2a1c9e-...",
                "details": [],
            }
        }
    )


class ApiErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
