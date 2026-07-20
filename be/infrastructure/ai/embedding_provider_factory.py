from config.settings import Settings
from domain.exceptions.errors import AIProviderUnavailableError
from domain.repositories.embedding_provider import EmbeddingProvider
from infrastructure.ai.gemini_embedding_provider import GeminiEmbeddingProvider
from infrastructure.ai.openai_embedding_provider import OpenAIEmbeddingProvider

_SUPPORTED_PROVIDERS = ("openai", "gemini")


def create_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """Mirrors infrastructure/ai/provider_factory.py's role for chat: the one
    place that knows about concrete embedding SDKs. Anthropic/Claude has no
    embeddings API, so this only ever resolves to OpenAI or Gemini regardless
    of what config.settings.ai_provider (chat) is set to."""
    provider_name = settings.embedding_provider.lower()
    retry_kwargs = {
        "max_retry_attempts": settings.ai_max_retry_attempts,
        "retry_base_delay": settings.ai_retry_base_delay_seconds,
    }

    if provider_name == "openai":
        if not settings.openai_api_key:
            raise AIProviderUnavailableError("OPENAI_API_KEY is not configured")
        return OpenAIEmbeddingProvider(
            settings.openai_api_key, settings.openai_embedding_model,
            settings.embedding_dimension, **retry_kwargs,
        )

    if provider_name == "gemini":
        if not settings.gemini_api_key:
            raise AIProviderUnavailableError("GEMINI_API_KEY is not configured")
        return GeminiEmbeddingProvider(
            settings.gemini_api_key, settings.gemini_embedding_model,
            settings.embedding_dimension, **retry_kwargs,
        )

    raise AIProviderUnavailableError(
        f"Unknown embedding provider: {settings.embedding_provider} (supported: {_SUPPORTED_PROVIDERS})"
    )
