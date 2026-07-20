import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from application.services.audit_log_service import AuditLogService
from application.services.compliance_assessment_service import ComplianceAssessmentService
from domain.repositories.compliance_gap_repository import ComplianceGapRepository
from domain.repositories.policy_repository import PolicyRepository
from domain.services.policy_health_calculator import calculate_policy_health
from domain.value_objects.dashboard import WidgetType

_CACHE_KEY_PREFIX = "aego:cache:dash:"
_MAX_POLICIES_SCANNED = 5_000
_MAX_AI_EVENTS_SCANNED = 5_000
_PAGE_SIZE = 200


class DashboardDataService:
    """Computes the live data for each of the 5 content widgets (Policy
    Health, Compliance Score, Recent Activity, Top Risk, AI Usage) by
    composing existing, already-tested services/repositories - no new
    business logic beyond policy_health_calculator, which had nothing to
    reuse. Results are cached per docs/05-database/08-redis-design.md §5
    (key `aego:cache:dash:{workspaceId}`, 60s TTL) - the cache is scoped to
    the workspace (data is identical for every user in it), not to the
    per-user DashboardWidget layout that references it. Redis failures
    fail open (compute fresh, same principle as RateLimitMiddleware) since
    caching is a performance optimization, not a correctness dependency."""

    def __init__(
        self,
        policy_repository: PolicyRepository,
        compliance_assessment_service: ComplianceAssessmentService,
        compliance_gap_repository: ComplianceGapRepository,
        audit_log_service: AuditLogService,
        redis: Redis | None,
        *,
        policy_stale_after_days: int = 90,
        ai_usage_window_days: int = 30,
        top_risk_limit: int = 10,
        recent_activity_limit: int = 10,
        cache_ttl_seconds: int = 60,
    ) -> None:
        self._policies = policy_repository
        self._compliance_assessments = compliance_assessment_service
        self._gaps = compliance_gap_repository
        self._audit_logs = audit_log_service
        self._redis = redis
        self._policy_stale_after_days = policy_stale_after_days
        self._ai_usage_window_days = ai_usage_window_days
        self._top_risk_limit = top_risk_limit
        self._recent_activity_limit = recent_activity_limit
        self._cache_ttl_seconds = cache_ttl_seconds

    async def get_widget_data(
        self, workspace_id: uuid.UUID, widget_type: WidgetType, *, config: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        # Only the default (no per-widget config override) computation is
        # cached - a customized limit/window would otherwise either poison
        # the shared cache for other widgets of the same type, or require a
        # combinatorial cache key. A config override always computes fresh.
        cacheable = not config
        if cacheable:
            cached = await self._read_cache(workspace_id, widget_type)
            if cached is not None:
                return cached

        data = await self._compute(workspace_id, widget_type, config or {})

        if cacheable:
            await self._write_cache(workspace_id, widget_type, data)
        return data

    async def _compute(
        self, workspace_id: uuid.UUID, widget_type: WidgetType, config: dict[str, Any]
    ) -> dict[str, Any]:
        if widget_type == WidgetType.POLICY_HEALTH:
            return await self._policy_health(workspace_id)
        if widget_type == WidgetType.COMPLIANCE_SCORE:
            return await self._compliance_score(workspace_id)
        if widget_type == WidgetType.RECENT_ACTIVITY:
            return await self._recent_activity(workspace_id, limit=config.get("limit", self._recent_activity_limit))
        if widget_type == WidgetType.TOP_RISK:
            return await self._top_risk(workspace_id, limit=config.get("limit", self._top_risk_limit))
        if widget_type == WidgetType.AI_USAGE:
            return await self._ai_usage(workspace_id, window_days=config.get("windowDays", self._ai_usage_window_days))
        raise ValueError(f"Unknown widget type: {widget_type}")  # pragma: no cover - exhaustive enum

    # -- Policy Health --------------------------------------------------

    async def _policy_health(self, workspace_id: uuid.UUID) -> dict[str, Any]:
        policies = await self._fetch_all_policies(workspace_id)
        result = calculate_policy_health(policies, stale_after_days=self._policy_stale_after_days)
        return {
            "healthScore": result.health_score,
            "totalPolicies": result.total_policies,
            "byStatus": result.by_status,
            "bySeverity": result.by_severity,
            "staleActivePolicies": result.stale_active_policies,
        }

    async def _fetch_all_policies(self, workspace_id: uuid.UUID) -> list:
        policies = []
        page = 0
        while len(policies) < _MAX_POLICIES_SCANNED:
            items, total = await self._policies.list_by_workspace(workspace_id, page=page, size=_PAGE_SIZE)
            if not items:
                break
            policies.extend(items)
            if len(items) < _PAGE_SIZE or len(policies) >= total:
                break
            page += 1
        return policies

    # -- Compliance Score -------------------------------------------------

    async def _compliance_score(self, workspace_id: uuid.UUID) -> dict[str, Any]:
        result = await self._compliance_assessments.compliance_score(workspace_id)
        return {
            "overallScore": result.overall,
            "coveredRequirements": result.covered_requirements,
            "missingRequirements": result.missing_requirements,
            "totalRequirements": result.total_requirements,
            "satisfiedControls": result.satisfied_controls,
            "totalControls": result.total_controls,
        }

    # -- Recent Activity ----------------------------------------------------

    async def _recent_activity(self, workspace_id: uuid.UUID, *, limit: int) -> dict[str, Any]:
        items, total = await self._audit_logs.list_audit_logs(workspace_id, page=0, size=limit)
        return {
            "items": [
                {
                    "id": str(entry.id),
                    "action": entry.action,
                    "entityType": entry.entity_type,
                    "eventType": entry.event_type.value,
                    "status": entry.status.value,
                    "userId": str(entry.user_id) if entry.user_id else None,
                    "createdAt": entry.created_at.isoformat(),
                }
                for entry in items
            ],
            "total": total,
        }

    # -- Top Risk -----------------------------------------------------------

    async def _top_risk(self, workspace_id: uuid.UUID, *, limit: int) -> dict[str, Any]:
        gaps = await self._gaps.list_open_by_workspace(workspace_id, limit=limit)
        return {
            "items": [
                {
                    "id": str(gap.id),
                    "assessmentId": str(gap.assessment_id),
                    "articleId": str(gap.article_id),
                    "severity": gap.severity.value,
                    "description": gap.description,
                    "status": gap.status.value,
                    "createdAt": gap.created_at.isoformat(),
                }
                for gap in gaps
            ],
        }

    # -- AI Usage -------------------------------------------------------

    async def _ai_usage(self, workspace_id: uuid.UUID, *, window_days: int) -> dict[str, Any]:
        date_from = datetime.now(timezone.utc) - timedelta(days=window_days)
        events = []
        page = 0
        while len(events) < _MAX_AI_EVENTS_SCANNED:
            items, total = await self._audit_logs.get_ai_activity(
                workspace_id, date_from=date_from, page=page, size=_PAGE_SIZE
            )
            if not items:
                break
            events.extend(items)
            if len(items) < _PAGE_SIZE or len(events) >= total:
                break
            page += 1

        by_action: dict[str, int] = {}
        for entry in events:
            by_action[entry.action] = by_action.get(entry.action, 0) + 1

        return {
            "totalEvents": len(events),
            "byAction": by_action,
            "windowDays": window_days,
        }

    # -- Cache ------------------------------------------------------------

    async def _read_cache(self, workspace_id: uuid.UUID, widget_type: WidgetType) -> dict[str, Any] | None:
        if self._redis is None:
            return None
        try:
            raw = await self._redis.get(_cache_key(workspace_id, widget_type))
        except RedisError:
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    async def _write_cache(self, workspace_id: uuid.UUID, widget_type: WidgetType, data: dict[str, Any]) -> None:
        if self._redis is None:
            return
        try:
            await self._redis.set(_cache_key(workspace_id, widget_type), json.dumps(data), ex=self._cache_ttl_seconds)
        except RedisError:
            pass


def _cache_key(workspace_id: uuid.UUID, widget_type: WidgetType) -> str:
    return f"{_CACHE_KEY_PREFIX}{workspace_id}:{widget_type.value}"
