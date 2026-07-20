from enum import StrEnum


class AIProviderName(StrEnum):
    GEMINI = "gemini"
    OPENAI = "openai"
    CLAUDE = "claude"


class MessageRole(StrEnum):
    USER = "USER"
    ASSISTANT = "ASSISTANT"
    SYSTEM = "SYSTEM"


class ConversationStatus(StrEnum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


class SuggestionType(StrEnum):
    """Matches infrastructure/database/migrations/mongodb/init_collections.js
    ai_suggestions.type enum, extended with RECOMMENDATION for the
    Recommendation capability (docs/08-ai/01-ai-capabilities.md:
    'Compliance Recommendation')."""

    POLICY = "POLICY"
    RULE = "RULE"
    OPTIMIZATION = "OPTIMIZATION"
    COMPLIANCE = "COMPLIANCE"
    EXPLANATION = "EXPLANATION"
    RECOMMENDATION = "RECOMMENDATION"


class SuggestionStatus(StrEnum):
    GENERATED = "GENERATED"
    REVIEWED = "REVIEWED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
