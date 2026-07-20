import uuid

import pytest

from application.services.dashboard_widget_service import DashboardWidgetService
from domain.exceptions.errors import EntityNotFoundError
from domain.value_objects.dashboard import WidgetDisplayType, WidgetSize, WidgetType
from tests.fakes import FakeAuditLogRepository, FakeDashboardWidgetRepository

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()
OTHER_USER_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    widgets = FakeDashboardWidgetRepository()
    audit = FakeAuditLogRepository()
    service = DashboardWidgetService(widgets, audit)
    return service, widgets, audit


async def test_list_widgets_provisions_defaults_on_first_visit(service_ctx):
    service, widgets, _audit = service_ctx
    result = await service.list_widgets(WORKSPACE_ID, USER_ID)

    assert len(result) == 5
    assert {w.widget_type for w in result} == {
        WidgetType.POLICY_HEALTH, WidgetType.COMPLIANCE_SCORE, WidgetType.TOP_RISK,
        WidgetType.RECENT_ACTIVITY, WidgetType.AI_USAGE,
    }
    assert [w.position for w in result] == [0, 1, 2, 3, 4]


async def test_list_widgets_does_not_reprovision_once_populated(service_ctx):
    service, widgets, _audit = service_ctx
    first = await service.list_widgets(WORKSPACE_ID, USER_ID)
    second = await service.list_widgets(WORKSPACE_ID, USER_ID)

    assert {w.id for w in first} == {w.id for w in second}


async def test_provisioning_is_scoped_per_user(service_ctx):
    service, _widgets, _audit = service_ctx
    user_widgets = await service.list_widgets(WORKSPACE_ID, USER_ID)
    other_user_widgets = await service.list_widgets(WORKSPACE_ID, OTHER_USER_ID)

    assert len(other_user_widgets) == 5
    assert {w.id for w in user_widgets}.isdisjoint({w.id for w in other_user_widgets})


async def test_add_widget_appends_at_next_position(service_ctx):
    service, widgets, audit = service_ctx
    await service.list_widgets(WORKSPACE_ID, USER_ID)  # 5 defaults, positions 0-4

    widget = await service.add_widget(
        WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID, display_type=WidgetDisplayType.STATISTIC,
    )

    assert widget.position == 5
    assert widget.display_type == WidgetDisplayType.STATISTIC
    assert "DASHBOARD_WIDGET_ADDED" in audit.actions()


async def test_add_widget_default_title_is_derived_from_type(service_ctx):
    service, *_ = service_ctx
    widget = await service.add_widget(WORKSPACE_ID, USER_ID, WidgetType.TOP_RISK, USER_ID)
    assert widget.title == "Top Risk"


async def test_update_widget_changes_fields(service_ctx):
    service, *_ = service_ctx
    widget = await service.add_widget(WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID)

    updated = await service.update_widget(
        WORKSPACE_ID, USER_ID, widget.id, USER_ID, title="Custom Title", size=WidgetSize.LARGE, is_visible=False,
    )

    assert updated.title == "Custom Title"
    assert updated.size == WidgetSize.LARGE
    assert updated.is_visible is False


async def test_update_widget_from_another_user_raises(service_ctx):
    service, *_ = service_ctx
    widget = await service.add_widget(WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID)

    with pytest.raises(EntityNotFoundError):
        await service.update_widget(WORKSPACE_ID, OTHER_USER_ID, widget.id, OTHER_USER_ID, title="Hijack")


async def test_update_widget_from_another_workspace_raises(service_ctx):
    service, *_ = service_ctx
    widget = await service.add_widget(WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID)

    with pytest.raises(EntityNotFoundError):
        await service.update_widget(OTHER_WORKSPACE_ID, USER_ID, widget.id, USER_ID, title="Hijack")


async def test_remove_widget(service_ctx):
    service, widgets, audit = service_ctx
    widget = await service.add_widget(WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID)

    await service.remove_widget(WORKSPACE_ID, USER_ID, widget.id, USER_ID)

    assert await widgets.get_by_id(widget.id) is None
    assert "DASHBOARD_WIDGET_REMOVED" in audit.actions()


async def test_remove_unknown_widget_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.remove_widget(WORKSPACE_ID, USER_ID, uuid.uuid4(), USER_ID)


async def test_reorder_widgets(service_ctx):
    service, *_ = service_ctx
    default_widgets = await service.list_widgets(WORKSPACE_ID, USER_ID)
    ids = [w.id for w in default_widgets]
    reversed_ids = list(reversed(ids))

    reordered = await service.reorder_widgets(WORKSPACE_ID, USER_ID, reversed_ids, USER_ID)

    assert [w.id for w in reordered] == reversed_ids
    assert [w.position for w in reordered] == [0, 1, 2, 3, 4]


async def test_reorder_with_unknown_id_raises(service_ctx):
    service, *_ = service_ctx
    await service.list_widgets(WORKSPACE_ID, USER_ID)

    with pytest.raises(EntityNotFoundError):
        await service.reorder_widgets(WORKSPACE_ID, USER_ID, [uuid.uuid4()], USER_ID)
