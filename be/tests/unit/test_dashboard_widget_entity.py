import uuid

from domain.entities.dashboard import DashboardWidget
from domain.value_objects.dashboard import WidgetDisplayType, WidgetSize, WidgetType

WORKSPACE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


def test_create_uses_default_display_type_for_widget_type():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.RECENT_ACTIVITY, USER_ID)
    assert widget.display_type == WidgetDisplayType.LIST


def test_create_derives_title_from_widget_type():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID)
    assert widget.title == "Ai Usage"


def test_create_honors_explicit_overrides():
    widget = DashboardWidget.create(
        WORKSPACE_ID, USER_ID, WidgetType.AI_USAGE, USER_ID,
        display_type=WidgetDisplayType.STATISTIC, title="My AI Usage", size=WidgetSize.LARGE,
    )
    assert widget.display_type == WidgetDisplayType.STATISTIC
    assert widget.title == "My AI Usage"
    assert widget.size == WidgetSize.LARGE


def test_move_to_updates_position_and_audit_fields():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.TOP_RISK, USER_ID)
    actor = uuid.uuid4()
    widget.move_to(3, actor)
    assert widget.position == 3
    assert widget.updated_by == actor


def test_resize():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.TOP_RISK, USER_ID)
    widget.resize(WidgetSize.SMALL, USER_ID)
    assert widget.size == WidgetSize.SMALL


def test_rename():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.TOP_RISK, USER_ID)
    widget.rename("New Title", USER_ID)
    assert widget.title == "New Title"


def test_update_config():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.TOP_RISK, USER_ID)
    widget.update_config({"limit": 5}, USER_ID)
    assert widget.config == {"limit": 5}


def test_set_visibility():
    widget = DashboardWidget.create(WORKSPACE_ID, USER_ID, WidgetType.TOP_RISK, USER_ID)
    widget.set_visibility(False, USER_ID)
    assert widget.is_visible is False
