import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from application.services.audit_log_service import AuditLogService
from application.services.compliance_assessment_service import ComplianceAssessmentService
from application.services.dashboard_data_service import DashboardDataService
from domain.entities.audit_log import AuditLog
from domain.entities.compliance import ComplianceGap
from domain.entities.policy import Policy
from domain.value_objects.audit import AuditEventType
from domain.value_objects.compliance import GapStatus
from domain.value_objects.dashboard import WidgetType
from domain.value_objects.enums import PolicyStatus, Severity
from tests.fakes import (
    FakeAuditLogRepository,
    FakeComplianceArticleRepository,
    FakeComplianceAssessmentRepository,
    FakeComplianceControlRepository,
    FakeComplianceFrameworkRepository,
    FakeComplianceGapRepository,
    FakePolicyComplianceRepository,
    FakePolicyRepository,
    FakePolicyVersionRepository,
    FakeRedisClient,
)

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()
ASSESSMENT_ID = uuid.uuid4()
ARTICLE_ID = uuid.uuid4()


def _policy(status: PolicyStatus) -> Policy:
    policy = Policy.create(WORKSPACE_ID, f"Policy {uuid.uuid4()}", None, Severity.MEDIUM, OWNER_ID)
    policy.status = status
    return policy


def _build_service(*, redis=None, policies=None, gaps_repo=None, audit_repo=None):
    audit_repo = audit_repo or FakeAuditLogRepository()
    gaps_repo = gaps_repo or FakeComplianceGapRepository()
    policy_repository = FakePolicyRepository(policies or [])
    compliance_service = ComplianceAssessmentService(
        assessment_repository=FakeComplianceAssessmentRepository(),
        gap_repository=gaps_repo,
        mapping_repository=FakePolicyComplianceRepository(policy_repository, FakePolicyVersionRepository()),
        framework_repository=FakeComplianceFrameworkRepository(),
        article_repository=FakeComplianceArticleRepository(),
        control_repository=FakeComplianceControlRepository(),
        audit_log_repository=audit_repo,
    )
    service = DashboardDataService(
        policy_repository=policy_repository,
        compliance_assessment_service=compliance_service,
        compliance_gap_repository=gaps_repo,
        audit_log_service=AuditLogService(audit_repo),
        redis=redis,
        policy_stale_after_days=90,
        ai_usage_window_days=30,
        top_risk_limit=10,
        recent_activity_limit=10,
        cache_ttl_seconds=60,
    )
    return service, audit_repo, gaps_repo


async def test_policy_health_widget_reflects_policy_repository():
    policies = [_policy(PolicyStatus.ACTIVE), _policy(PolicyStatus.ACTIVE), _policy(PolicyStatus.DRAFT)]
    service, *_ = _build_service(policies=policies)

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.POLICY_HEALTH)

    assert data["totalPolicies"] == 3
    assert round(data["healthScore"], 2) == 66.67


async def test_compliance_score_widget_with_no_frameworks_is_zero():
    service, *_ = _build_service()

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.COMPLIANCE_SCORE)

    assert data["overallScore"] == 0.0
    assert data["totalRequirements"] == 0


async def test_recent_activity_widget_returns_workspace_entries():
    audit_repo = FakeAuditLogRepository()
    await audit_repo.add(AuditLog.record(OWNER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await audit_repo.add(AuditLog.record(OWNER_ID, "Policy", None, "POLICY_CREATED", workspace_id=OTHER_WORKSPACE_ID))
    service, *_ = _build_service(audit_repo=audit_repo)

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.RECENT_ACTIVITY)

    assert data["total"] == 1
    assert data["items"][0]["action"] == "POLICY_CREATED"


async def test_top_risk_widget_only_returns_open_gaps_for_the_workspace():
    gaps_repo = FakeComplianceGapRepository()
    open_gap = ComplianceGap.create(ASSESSMENT_ID, ARTICLE_ID, Severity.CRITICAL, "Missing encryption control")
    await gaps_repo.add(open_gap)
    gaps_repo.register_assessment_workspace(ASSESSMENT_ID, WORKSPACE_ID)

    other_assessment_id = uuid.uuid4()
    other_workspace_gap = ComplianceGap.create(other_assessment_id, ARTICLE_ID, Severity.CRITICAL, "Other workspace")
    await gaps_repo.add(other_workspace_gap)
    gaps_repo.register_assessment_workspace(other_assessment_id, OTHER_WORKSPACE_ID)

    resolved_gap = ComplianceGap.create(ASSESSMENT_ID, ARTICLE_ID, Severity.HIGH, "Already fixed")
    resolved_gap.status = GapStatus.RESOLVED
    await gaps_repo.add(resolved_gap)

    service, *_ = _build_service(gaps_repo=gaps_repo)

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.TOP_RISK)

    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == str(open_gap.id)


async def test_ai_usage_widget_counts_events_within_window():
    audit_repo = FakeAuditLogRepository()
    in_window = AuditLog.record(
        OWNER_ID, "AIConversation", None, "AI_CHAT_MESSAGE_SENT", workspace_id=WORKSPACE_ID,
        event_type=AuditEventType.AI,
    )
    await audit_repo.add(in_window)

    out_of_window = AuditLog.record(
        OWNER_ID, "AIConversation", None, "AI_CHAT_MESSAGE_SENT", workspace_id=WORKSPACE_ID,
        event_type=AuditEventType.AI,
    )
    out_of_window.created_at = datetime.now(timezone.utc) - timedelta(days=60)
    await audit_repo.add(out_of_window)

    service, *_ = _build_service(audit_repo=audit_repo)

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.AI_USAGE)

    assert data["totalEvents"] == 1
    assert data["byAction"]["AI_CHAT_MESSAGE_SENT"] == 1


async def test_default_computation_is_served_from_cache():
    redis = FakeRedisClient()
    cache_key = f"aego:cache:dash:{WORKSPACE_ID}:{WidgetType.POLICY_HEALTH.value}"
    await redis.set(cache_key, json.dumps({"healthScore": 42.0, "totalPolicies": 1, "cached": True}))

    service, *_ = _build_service(redis=redis, policies=[_policy(PolicyStatus.ACTIVE)])

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.POLICY_HEALTH)

    assert data == {"healthScore": 42.0, "totalPolicies": 1, "cached": True}


async def test_computation_result_is_written_to_cache():
    redis = FakeRedisClient()
    service, *_ = _build_service(redis=redis, policies=[_policy(PolicyStatus.ACTIVE)])

    await service.get_widget_data(WORKSPACE_ID, WidgetType.POLICY_HEALTH)

    cache_key = f"aego:cache:dash:{WORKSPACE_ID}:{WidgetType.POLICY_HEALTH.value}"
    assert await redis.get(cache_key) is not None


async def test_config_override_bypasses_cache():
    redis = FakeRedisClient()
    service, *_ = _build_service(redis=redis)

    await service.get_widget_data(WORKSPACE_ID, WidgetType.TOP_RISK, config={"limit": 1})

    cache_key = f"aego:cache:dash:{WORKSPACE_ID}:{WidgetType.TOP_RISK.value}"
    assert await redis.get(cache_key) is None


async def test_redis_outage_fails_open_and_still_computes():
    redis = FakeRedisClient(fail=True)
    service, *_ = _build_service(redis=redis, policies=[_policy(PolicyStatus.ACTIVE)])

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.POLICY_HEALTH)

    assert data["totalPolicies"] == 1


async def test_no_redis_client_still_computes():
    service, *_ = _build_service(redis=None, policies=[_policy(PolicyStatus.ACTIVE)])

    data = await service.get_widget_data(WORKSPACE_ID, WidgetType.POLICY_HEALTH)

    assert data["totalPolicies"] == 1
