import json
import uuid

import pytest

from application.services.policy_explainer_service import PolicyExplainerService
from application.services.policy_generator_service import PolicyGeneratorService
from application.services.policy_optimizer_service import PolicyOptimizerService
from application.services.policy_service import PolicyService
from application.services.recommendation_service import RecommendationService
from domain.exceptions.errors import AIResponseParseError, EntityNotFoundError
from domain.value_objects.ai import SuggestionType
from domain.value_objects.enums import Severity
from tests.fakes import (
    FakeAISuggestionRepository,
    FakeAuditLogRepository,
    FakeModelProvider,
    FakePolicyRepository,
    FakePolicyVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()

GENERATION_JSON = json.dumps(
    {
        "name": "Block SSN in Email",
        "description": "Blocks SSNs in outbound email",
        "severity": "HIGH",
        "rules": [{"condition": {"field": "content", "operator": "CONTAINS", "value": "ssn"}, "action": "BLOCK"}],
        "reasoning": "SSNs are sensitive PII",
        "confidence": 0.87,
    }
)

OPTIMIZATION_JSON = json.dumps(
    {"findings": [{"title": "Redundant rule", "description": "...", "severity": "LOW", "suggestedFix": "merge"}], "confidence": 0.6}
)


@pytest.fixture
def repos():
    return {
        "policies": FakePolicyRepository(),
        "versions": FakePolicyVersionRepository(),
        "suggestions": FakeAISuggestionRepository(),
        "audit": FakeAuditLogRepository(),
    }


async def _seeded_version(repos):
    policy_service = PolicyService(repos["policies"], repos["versions"], repos["audit"])
    policy = await policy_service.create_policy(
        workspace_id=WORKSPACE_ID, name="Existing Policy", description=None,
        severity=Severity.MEDIUM, owner_id=OWNER_ID,
    )
    version = (await policy_service.list_versions(WORKSPACE_ID, policy.id))[0]
    return policy_service, policy, version


# -- Policy Generator ---------------------------------------------------


async def test_generate_policy_creates_draft_policy_and_suggestion(repos):
    policy_service = PolicyService(repos["policies"], repos["versions"], repos["audit"])
    model = FakeModelProvider()
    model.queue_response(GENERATION_JSON)
    service = PolicyGeneratorService(policy_service, repos["suggestions"], model, repos["audit"])

    policy, suggestion = await service.generate_policy(
        workspace_id=WORKSPACE_ID, actor_id=OWNER_ID,
        requirement="Block SSNs in outbound email", target_industry="Banking",
    )

    assert policy.name == "Block SSN in Email"
    assert policy.severity == Severity.HIGH
    assert suggestion.suggestion_type == SuggestionType.POLICY
    assert suggestion.confidence == 0.87
    assert suggestion.content["reasoning"] == "SSNs are sensitive PII"
    assert "AI_POLICY_GENERATED" in repos["audit"].actions()

    # the suggestion is attached to the real Draft v1 that was created
    versions = await policy_service.list_versions(WORKSPACE_ID, policy.id)
    assert suggestion.policy_version_id == str(versions[0].id)


async def test_generate_policy_falls_back_to_medium_severity_on_bad_value(repos):
    policy_service = PolicyService(repos["policies"], repos["versions"], repos["audit"])
    model = FakeModelProvider()
    model.queue_response(json.dumps({"name": "Weird Policy", "severity": "not-a-real-severity"}))
    service = PolicyGeneratorService(policy_service, repos["suggestions"], model, repos["audit"])

    policy, _ = await service.generate_policy(
        workspace_id=WORKSPACE_ID, actor_id=OWNER_ID, requirement="x", target_industry="Retail"
    )
    assert policy.severity == Severity.MEDIUM


async def test_generate_policy_raises_on_non_json_response(repos):
    policy_service = PolicyService(repos["policies"], repos["versions"], repos["audit"])
    model = FakeModelProvider()
    model.queue_response("Sorry, I cannot help with that.")
    service = PolicyGeneratorService(policy_service, repos["suggestions"], model, repos["audit"])

    with pytest.raises(AIResponseParseError):
        await service.generate_policy(
            workspace_id=WORKSPACE_ID, actor_id=OWNER_ID, requirement="x", target_industry="Retail"
        )


async def test_generate_policy_strips_markdown_code_fences(repos):
    policy_service = PolicyService(repos["policies"], repos["versions"], repos["audit"])
    model = FakeModelProvider()
    model.queue_response(f"```json\n{GENERATION_JSON}\n```")
    service = PolicyGeneratorService(policy_service, repos["suggestions"], model, repos["audit"])

    policy, suggestion = await service.generate_policy(
        workspace_id=WORKSPACE_ID, actor_id=OWNER_ID, requirement="x", target_industry="Retail"
    )
    assert policy.name == "Block SSN in Email"


# -- Optimizer / Explainer / Recommendation (share BaseAIGenerationService) --


async def test_optimize_policy_stores_suggestion_against_the_version(repos):
    _, policy, version = await _seeded_version(repos)
    model = FakeModelProvider()
    model.queue_response(OPTIMIZATION_JSON)
    service = PolicyOptimizerService(repos["policies"], repos["versions"], repos["suggestions"], model, repos["audit"])

    suggestion = await service.optimize_policy(
        workspace_id=WORKSPACE_ID, policy_id=policy.id, version_id=version.id,
        actor_id=OWNER_ID, current_rules_summary="rule1: block ssn",
    )
    assert suggestion.suggestion_type == SuggestionType.OPTIMIZATION
    assert suggestion.policy_version_id == str(version.id)
    assert "AI_POLICY_OPTIMIZED" in repos["audit"].actions()

    stored = await repos["suggestions"].list_by_policy_version(str(version.id))
    assert len(stored) == 1


async def test_explain_policy(repos):
    _, policy, version = await _seeded_version(repos)
    model = FakeModelProvider()
    model.queue_response(json.dumps({"summary": "This blocks SSNs.", "ruleExplanations": [], "confidence": 0.9}))
    service = PolicyExplainerService(repos["policies"], repos["versions"], repos["suggestions"], model, repos["audit"])

    suggestion = await service.explain_policy(
        workspace_id=WORKSPACE_ID, policy_id=policy.id, version_id=version.id,
        actor_id=OWNER_ID, current_rules_summary="rule1: block ssn",
    )
    assert suggestion.suggestion_type == SuggestionType.EXPLANATION
    assert suggestion.content["summary"] == "This blocks SSNs."
    assert "AI_POLICY_EXPLAINED" in repos["audit"].actions()


async def test_recommend_includes_compliance_frameworks_in_prompt(repos):
    _, policy, version = await _seeded_version(repos)
    model = FakeModelProvider()
    model.queue_response(json.dumps({"recommendations": [], "confidence": 0.5}))
    service = RecommendationService(repos["policies"], repos["versions"], repos["suggestions"], model, repos["audit"])

    suggestion = await service.recommend(
        workspace_id=WORKSPACE_ID, policy_id=policy.id, version_id=version.id,
        actor_id=OWNER_ID, current_rules_summary="rule1", compliance_frameworks=["PDPL_VN", "ISO_27001"],
    )
    assert suggestion.suggestion_type == SuggestionType.RECOMMENDATION
    sent_system_prompt = model.requests[0].system_prompt
    assert "PDPL_VN, ISO_27001" in sent_system_prompt
    assert "AI_RECOMMENDATION_GENERATED" in repos["audit"].actions()


async def test_generation_enforces_workspace_isolation(repos):
    _, policy, version = await _seeded_version(repos)
    model = FakeModelProvider()
    service = PolicyOptimizerService(repos["policies"], repos["versions"], repos["suggestions"], model, repos["audit"])
    with pytest.raises(EntityNotFoundError):
        await service.optimize_policy(
            workspace_id=OTHER_WORKSPACE_ID, policy_id=policy.id, version_id=version.id,
            actor_id=OWNER_ID, current_rules_summary="x",
        )


async def test_generation_rejects_version_from_a_different_policy(repos):
    policy_service, policy_a, _ = await _seeded_version(repos)
    policy_b = await policy_service.create_policy(
        workspace_id=WORKSPACE_ID, name="Policy B", description=None,
        severity=Severity.LOW, owner_id=OWNER_ID,
    )
    version_b = (await policy_service.list_versions(WORKSPACE_ID, policy_b.id))[0]

    model = FakeModelProvider()
    service = PolicyExplainerService(repos["policies"], repos["versions"], repos["suggestions"], model, repos["audit"])
    with pytest.raises(EntityNotFoundError):
        await service.explain_policy(
            workspace_id=WORKSPACE_ID, policy_id=policy_a.id, version_id=version_b.id,
            actor_id=OWNER_ID, current_rules_summary="x",
        )
