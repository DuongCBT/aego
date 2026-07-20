import uuid

from application.services.ai_response_parsing import parse_json_response, safe_confidence
from domain.entities.ai import AISuggestion
from domain.entities.audit_log import AuditLog
from domain.entities.policy_version import PolicyVersion
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.ai_suggestion_repository import AISuggestionRepository
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.model_provider import ChatMessage, CompletionRequest, ModelProvider
from domain.repositories.policy_repository import PolicyRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.services.prompt_composer import PromptContext, compose_prompt
from domain.services.prompt_templates import PromptTemplate
from domain.value_objects.ai import MessageRole, SuggestionType


class BaseAIGenerationService:
    """Shared orchestration for every 'compose prompt -> call model -> parse
    JSON -> store as a Draft AISuggestion -> audit' capability that operates
    on an EXISTING PolicyVersion (Optimizer, Explainer, Recommendation).
    Policy Generator does not inherit this: it has no existing version to
    require (it creates the Policy), so it composes the same steps itself in
    application/services/policy_generator_service.py."""

    def __init__(
        self,
        policy_repository: PolicyRepository,
        policy_version_repository: PolicyVersionRepository,
        suggestion_repository: AISuggestionRepository,
        model_provider: ModelProvider,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._policies = policy_repository
        self._versions = policy_version_repository
        self._suggestions = suggestion_repository
        self._model = model_provider
        self._audit_logs = audit_log_repository

    async def require_version(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID
    ) -> PolicyVersion:
        policy = await self._policies.get_by_id(workspace_id, policy_id)
        if policy is None or policy.is_deleted():
            raise EntityNotFoundError("Policy", str(policy_id))
        version = await self._versions.get_by_id(version_id)
        if version is None or version.policy_id != policy.id:
            raise EntityNotFoundError("PolicyVersion", str(version_id))
        return version

    async def generate_suggestion(
        self,
        *,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        template: PromptTemplate,
        suggestion_type: SuggestionType,
        variables: dict[str, str],
        user_request: str,
        business_task: str,
        audit_action: str,
        compliance_frameworks: list[str] | None = None,
    ) -> AISuggestion:
        version = await self.require_version(workspace_id, policy_id, version_id)

        context = PromptContext(
            workspace_name=str(workspace_id),
            business_task=business_task,
            compliance_frameworks=compliance_frameworks or [],
        )
        composed = compose_prompt(template, variables, context, user_request)

        result = await self._model.complete(
            CompletionRequest(
                system_prompt=composed.system_prompt,
                messages=[ChatMessage(role=MessageRole.USER, content=composed.user_prompt)],
                json_response=True,
            )
        )
        parsed = parse_json_response(result.content)

        suggestion = await self._suggestions.add(
            AISuggestion.create(
                str(version.id), suggestion_type, parsed, confidence=safe_confidence(parsed.get("confidence"))
            )
        )

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", version.id, audit_action,
                {
                    "suggestionId": suggestion.id,
                    "provider": result.provider.value,
                    "promptTemplate": composed.template_name,
                },
            )
        )
        return suggestion
