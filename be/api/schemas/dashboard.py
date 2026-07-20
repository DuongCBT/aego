import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.value_objects.dashboard import WidgetDisplayType, WidgetSize, WidgetType


class DashboardWidgetResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "workspace_id": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d",
                "user_id": "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "widget_type": "COMPLIANCE_SCORE",
                "display_type": "STATISTIC",
                "title": "Compliance Score",
                "position": 1,
                "size": "MEDIUM",
                "config": {},
                "is_visible": True,
                "created_at": "2026-07-01T09:00:00Z",
                "updated_at": "2026-07-13T08:15:00Z",
            }
        },
    )

    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    widget_type: WidgetType
    display_type: WidgetDisplayType
    title: str
    position: int
    size: WidgetSize
    config: dict[str, Any]
    is_visible: bool
    created_at: datetime
    updated_at: datetime


class DashboardWidgetListResponse(BaseModel):
    items: list[DashboardWidgetResponse]


class CreateWidgetRequest(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={"example": {"widgetType": "TOP_RISK", "displayType": "LIST", "size": "MEDIUM"}},
    )

    widget_type: WidgetType = Field(alias="widgetType")
    display_type: WidgetDisplayType | None = Field(default=None, alias="displayType")
    title: str | None = Field(default=None, min_length=1, max_length=255)
    size: WidgetSize = WidgetSize.MEDIUM
    config: dict[str, Any] | None = None


class UpdateWidgetRequest(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={"example": {"title": "My Top Risks", "size": "LARGE", "isVisible": True}},
    )

    title: str | None = Field(default=None, min_length=1, max_length=255)
    size: WidgetSize | None = None
    display_type: WidgetDisplayType | None = Field(default=None, alias="displayType")
    config: dict[str, Any] | None = None
    is_visible: bool | None = Field(default=None, alias="isVisible")


class ReorderWidgetsRequest(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "orderedWidgetIds": [
                    "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                    "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                ]
            }
        },
    )

    ordered_widget_ids: list[uuid.UUID] = Field(alias="orderedWidgetIds", min_length=1)


class WidgetWithDataResponse(BaseModel):
    widget: DashboardWidgetResponse
    data: dict[str, Any]


class DashboardSummaryResponse(BaseModel):
    widgets: list[WidgetWithDataResponse]


class WidgetDataResponse(BaseModel):
    widget_type: WidgetType
    data: dict[str, Any]
