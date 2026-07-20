from enum import StrEnum


class WidgetType(StrEnum):
    """The 5 dashboard content bullets (docs/01-product/01-product-overview.md
    §Dashboard, docs/02-requirements/01-functional-requirements.md §7): what
    data a widget shows. Distinct from WidgetDisplayType, which controls how
    it is rendered."""

    POLICY_HEALTH = "POLICY_HEALTH"
    COMPLIANCE_SCORE = "COMPLIANCE_SCORE"
    RECENT_ACTIVITY = "RECENT_ACTIVITY"
    TOP_RISK = "TOP_RISK"
    AI_USAGE = "AI_USAGE"


class WidgetDisplayType(StrEnum):
    """How the frontend should render a widget's data. STATISTIC and CHART
    are the two bullets explicitly requested; LIST was added out of
    necessity — Recent Activity and Top Risk are feeds/rankings, and forcing
    them into a single number (STATISTIC) or a data series (CHART) would
    misrepresent the data they actually carry."""

    STATISTIC = "STATISTIC"
    CHART = "CHART"
    LIST = "LIST"


class WidgetSize(StrEnum):
    SMALL = "SMALL"
    MEDIUM = "MEDIUM"
    LARGE = "LARGE"


# Sensible default so newly provisioned widgets render reasonably without
# the caller having to know every content type's "natural" shape.
DEFAULT_DISPLAY_TYPE_BY_WIDGET_TYPE: dict[WidgetType, WidgetDisplayType] = {
    WidgetType.POLICY_HEALTH: WidgetDisplayType.STATISTIC,
    WidgetType.COMPLIANCE_SCORE: WidgetDisplayType.STATISTIC,
    WidgetType.RECENT_ACTIVITY: WidgetDisplayType.LIST,
    WidgetType.TOP_RISK: WidgetDisplayType.LIST,
    WidgetType.AI_USAGE: WidgetDisplayType.CHART,
}
