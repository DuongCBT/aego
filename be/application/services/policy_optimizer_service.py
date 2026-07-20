import uuid

from application.services.base_ai_generation_service import BaseAIGenerationService
from domain.entities.ai import AISuggestion
from domain.services.prompt_templates import POLICY_OPTIMIZATION
from domain.value_objects.ai import SuggestionType


class PolicyOptimizerService(BaseAIGenerationService):
    """docs/08-ai/01-ai-capabilities.md: 'Policy Optimization — merge
    duplicate rules, remove unused conditions, improve regex, simplify
    logic, reduce performance cost.' Advisory only - never modifies the
    policy directly; produces a Draft AISuggestion for human review."""

    async def optimize_policy(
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
            template=POLICY_OPTIMIZATION,
            suggestion_type=SuggestionType.OPTIMIZATION,
            variables={},
            user_request=(
                "Here are the current rules of this policy:\n" + current_rules_summary
            ),
            business_task="Optimize Policy",
            audit_action="AI_POLICY_OPTIMIZED",
        )
