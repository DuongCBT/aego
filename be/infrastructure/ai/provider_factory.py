from config.settings import Settings
from domain.exceptions.errors import AIProviderUnavailableError
from domain.repositories.model_provider import ModelProvider
from domain.value_objects.ai import AIProviderName
from infrastructure.ai.claude_provider import ClaudeModelProvider
from infrastructure.ai.gemini_provider import GeminiModelProvider
from infrastructure.ai.openai_provider import OpenAIModelProvider


def create_model_provider(settings: Settings) -> ModelProvider:
    """The one place that knows about concrete SDKs. Everywhere else in the
    application depends only on the ModelProvider interface, so switching
    providers is exactly this: change AI_PROVIDER (+ the matching API key) in
    settings — no code changes anywhere else (docs/08-ai/01-ai-capabilities.md:
    'business logic must not depend on a single provider')."""
    try:
        provider_name = AIProviderName(settings.ai_provider.lower())
    except ValueError as exc:
        raise AIProviderUnavailableError(f"Unknown AI provider: {settings.ai_provider}") from exc

    retry_kwargs = {
        "max_retry_attempts": settings.ai_max_retry_attempts,
        "retry_base_delay": settings.ai_retry_base_delay_seconds,
    }

    if provider_name == AIProviderName.GEMINI:
        if not settings.gemini_api_key:
            raise AIProviderUnavailableError("GEMINI_API_KEY is not configured")
        return GeminiModelProvider(settings.gemini_api_key, settings.gemini_model, **retry_kwargs)

    if provider_name == AIProviderName.OPENAI:
        if not settings.openai_api_key:
            raise AIProviderUnavailableError("OPENAI_API_KEY is not configured")
        return OpenAIModelProvider(settings.openai_api_key, settings.openai_model, **retry_kwargs)

    if provider_name == AIProviderName.CLAUDE:
        if not settings.claude_api_key:
            raise AIProviderUnavailableError("CLAUDE_API_KEY is not configured")
        return ClaudeModelProvider(settings.claude_api_key, settings.claude_model, **retry_kwargs)

    raise AIProviderUnavailableError(f"Unhandled AI provider: {provider_name}")  # pragma: no cover
