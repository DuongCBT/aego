from openai import (
    APIConnectionError,
    APITimeoutError,
    AsyncOpenAI,
    InternalServerError,
    OpenAIError,
    RateLimitError,
)

from domain.exceptions.errors import AIProviderError, AIProviderTransientError
from domain.repositories.embedding_provider import EmbeddingProvider
from domain.services.data_masking import mask_secrets_in_text
from infrastructure.ai.retry import with_retry

_TRANSIENT_ERRORS = (APIConnectionError, APITimeoutError, RateLimitError, InternalServerError)


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(
        self, api_key: str, model: str, dimension: int,
        *, max_retry_attempts: int = 3, retry_base_delay: float = 0.5,
    ) -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model
        self._dimension = dimension
        self._max_retry_attempts = max_retry_attempts
        self._retry_base_delay = retry_base_delay

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, texts: list[str]) -> list[list[float]]:
        async def _call() -> list[list[float]]:
            try:
                response = await self._client.embeddings.create(
                    input=texts, model=self._model, dimensions=self._dimension,
                )
            except _TRANSIENT_ERRORS as exc:
                raise AIProviderTransientError(mask_secrets_in_text(str(exc))) from exc
            except OpenAIError as exc:
                raise AIProviderError(mask_secrets_in_text(str(exc))) from exc
            return [item.embedding for item in response.data]

        return await with_retry(
            _call, max_attempts=self._max_retry_attempts, base_delay_seconds=self._retry_base_delay
        )
