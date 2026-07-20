import uuid

from application.services.base_ai_generation_service import BaseAIGenerationService
from domain.entities.ai import AISuggestion
from domain.services.prompt_templates import POLICY_EXPLANATION
from domain.value_objects.ai import SuggestionType


class PolicyExplainerService(BaseAIGenerationService):
    """docs/08-ai/01-ai-capabilities.md: 'Policy Explanation — what it does,
    why a rule exists, risk addressed, compliance objective, impact on
    users. Understandable by technical & non-technical users.' Persisted as
    an AISuggestion (type=EXPLANATION) so every explanation stays
    auditable, same as every other AI interaction."""

    async def explain_policy(
        self,
        *,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        current_rules_summary: str,
    ) -> AISuggestion:
        return await self.generate_suggestion(
            workspace_id=workspace_id,
            policy_id=policy_id,
            version_id=version_id,
            actor_id=actor_id,
            template=POLICY_EXPLANATION,
            suggestion_type=SuggestionType.EXPLANATION,
            variables={},
            user_request=(
                "Explain this policy in plain language. Its rules are:\n" + current_rules_summary
            ),
            business_task="Explain Policy",
            audit_action="AI_POLICY_EXPLAINED",
        )
