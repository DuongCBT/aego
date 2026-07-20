import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.value_objects.notification import NotificationChannel, NotificationStatus


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    channel: NotificationChannel
    recipient: str
    recipient_user_id: uuid.UUID | None
    template_code: str | None
    subject: str | None
    body: str
    status: NotificationStatus
    retry_count: int
    max_retries: int
    next_retry_at: datetime | None
    last_error: str | None
    sent_at: datetime | None
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class EnqueueNotificationRequest(BaseModel):
    channel: NotificationChannel
    recipient: str = Field(min_length=1, max_length=512)
    recipient_user_id: uuid.UUID | None = Field(default=None, alias="recipientUserId")
    template_code: str | None = Field(default=None, alias="templateCode")
    variables: dict[str, Any] = Field(default_factory=dict)
    subject: str | None = None
    body: str | None = None
    max_retries: int = Field(default=3, alias="maxRetries", ge=0, le=10)

    model_config = ConfigDict(populate_by_name=True)


class UnreadCountResponse(BaseModel):
    unread_count: int


class ProcessRetriesResponse(BaseModel):
    processed: int


# -- Template ---------------------------------------------------------------


class NotificationTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    code: str
    channel: NotificationChannel
    name: str
    subject_template: str | None
    body_template: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class NotificationTemplateListResponse(BaseModel):
    items: list[NotificationTemplateResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class CreateTemplateRequest(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    channel: NotificationChannel
    name: str = Field(min_length=1, max_length=255)
    body_template: str = Field(alias="bodyTemplate", min_length=1)
    subject_template: str | None = Field(default=None, alias="subjectTemplate")

    model_config = ConfigDict(populate_by_name=True)


class UpdateTemplateRequest(BaseModel):
    name: str | None = None
    subject_template: str | None = Field(default=None, alias="subjectTemplate")
    body_template: str | None = Field(default=None, alias="bodyTemplate")

    model_config = ConfigDict(populate_by_name=True)


# -- Channel Config -----------------------------------------------------


class NotificationChannelConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    channel: NotificationChannel
    webhook_url: str
    extra_headers: dict[str, str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ConfigureChannelRequest(BaseModel):
    channel: NotificationChannel
    webhook_url: str = Field(alias="webhookUrl", min_length=1)
    extra_headers: dict[str, str] = Field(default_factory=dict, alias="extraHeaders")

    model_config = ConfigDict(populate_by_name=True)
