import uuid

from application.services.base_ai_generation_service import BaseAIGenerationService
from domain.entities.ai import AISuggestion
from domain.services.prompt_templates import COMPLIANCE_RECOMMENDATION
from domain.value_objects.ai import SuggestionType


class RecommendationService(BaseAIGenerationService):
    """docs/08-ai/01-ai-capabilities.md: 'Compliance Recommendation —
    recommends new controls, better mappings, required documentation,
    additional approvals, regulatory references.' Scoped to one
    PolicyVersion's rules against the given frameworks (workspace-wide
    recommendations spanning multiple policies are a natural follow-up, not
    built here)."""

    async def recommend(
        self,
        *,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        current_rules_summary: str,
        compliance_frameworks: list[str],
    ) -> AISuggestion:
        return await self.generate_suggestion(
            workspace_id=workspace_id,
            policy_id=policy_id,
            version_id=version_id,
            actor_id=actor_id,
            template=COMPLIANCE_RECOMMENDATION,
            suggestion_type=SuggestionType.RECOMMENDATION,
            variables={},
            user_request=(
                "Recommend compliance improvements for this policy's rules:\n"
                + current_rules_summary
            ),
            business_task="Compliance Recommendation",
            audit_action="AI_RECOMMENDATION_GENERATED",
            compliance_frameworks=compliance_frameworks,
        )
