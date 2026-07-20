import uuid

from application.services.ai_response_parsing import parse_json_response, safe_confidence
from application.services.policy_service import PolicyService
from domain.entities.ai import AISuggestion
from domain.entities.audit_log import AuditLog
from domain.entities.policy import Policy
from domain.repositories.ai_suggestion_repository import AISuggestionRepository
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.model_provider import ChatMessage, CompletionRequest, ModelProvider
from domain.services.prompt_composer import PromptContext, compose_prompt
from domain.services.prompt_templates import POLICY_GENERATION
from domain.value_objects.ai import MessageRole, SuggestionType
from domain.value_objects.enums import Severity

_VALID_SEVERITIES = {s.value for s in Severity}
_DEFAULT_SEVERITY = Severity.MEDIUM


class PolicyGeneratorService:
    """docs/03-domain/02-policy-lifecycle.md's generation flow: 'Business
    Requirement -> ... -> Generate Draft Policy -> ... -> Create Draft
    Version -> User Review -> Save Draft'. Unlike Optimizer/Explainer/
    Recommendation, there is no existing PolicyVersion to attach to yet, so
    this creates one (always a Draft, via the same PolicyService every
    manual 'create policy' call uses — no bypass of its uniqueness/audit
    rules) and stores the AI's structured output as an AISuggestion against
    it, exactly like every other capability, so it stays reviewable rather
    than silently becoming the policy's real content."""

    def __init__(
        self,
        policy_service: PolicyService,
        suggestion_repository: AISuggestionRepository,
        model_provider: ModelProvider,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._policy_service = policy_service
        self._suggestions = suggestion_repository
        self._model = model_provider
        self._audit_logs = audit_log_repository

    async def generate_policy(
        self,
        *,
        workspace_id: uuid.UUID,
        actor_id: uuid.UUID,
        requirement: str,
        target_industry: str,
    ) -> tuple[Policy, AISuggestion]:
        context = PromptContext(workspace_name=str(workspace_id), business_task="Generate Policy")
        composed = compose_prompt(
            POLICY_GENERATION, {"targetIndustry": target_industry}, context, requirement
        )

        result = await self._model.complete(
            CompletionRequest(
                system_prompt=composed.system_prompt,
                messages=[ChatMessage(role=MessageRole.USER, content=composed.user_prompt)],
                json_response=True,
            )
        )
        parsed = parse_json_response(result.content)

        policy = await self._policy_service.create_policy(
            workspace_id=workspace_id,
            name=str(parsed.get("name") or f"AI-Generated Policy ({target_industry})"),
            description=parsed.get("description"),
            severity=_safe_severity(parsed.get("severity")),
            owner_id=actor_id,
        )
        draft_version = (await self._policy_service.list_versions(workspace_id, policy.id))[0]

        suggestion = await self._suggestions.add(
            AISuggestion.create(
                str(draft_version.id),
                SuggestionType.POLICY,
                parsed,
                confidence=safe_confidence(parsed.get("confidence")),
            )
        )

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", draft_version.id, "AI_POLICY_GENERATED",
                {
                    "suggestionId": suggestion.id,
                    "provider": result.provider.value,
                    "promptTemplate": composed.template_name,
                },
            )
        )
        return policy, suggestion


def _safe_severity(value: object) -> Severity:
    if isinstance(value, str) and value.upper() in _VALID_SEVERITIES:
        return Severity(value.upper())
    return _DEFAULT_SEVERITY
