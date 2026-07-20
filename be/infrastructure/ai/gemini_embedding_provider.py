from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from domain.exceptions.errors import AIProviderError, AIProviderTransientError
from domain.repositories.embedding_provider import EmbeddingProvider
from domain.services.data_masking import mask_secrets_in_text
from infrastructure.ai.retry import with_retry


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Gemini's embedding models support Matryoshka Representation Learning
    (MRL) truncation via output_dimensionality, which is how this adapter
    hits the DB-fixed 1536 dimension (config.settings.embedding_dimension)
    even though the model's native output is larger."""

    def __init__(
        self, api_key: str, model: str, dimension: int,
        *, max_retry_attempts: int = 3, retry_base_delay: float = 0.5,
    ) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._dimension = dimension
        self._max_retry_attempts = max_retry_attempts
        self._retry_base_delay = retry_base_delay

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, texts: list[str]) -> list[list[float]]:
        async def _call() -> list[list[float]]:
            try:
                response = await self._client.aio.models.embed_content(
                    model=self._model,
                    contents=texts,
                    config=genai_types.EmbedContentConfig(
                        output_dimensionality=self._dimension, task_type="RETRIEVAL_DOCUMENT"
                    ),
                )
            except genai_errors.APIError as exc:
                raise _map_error(exc) from exc
            return [embedding.values for embedding in response.embeddings]

        return await with_retry(
            _call, max_attempts=self._max_retry_attempts, base_delay_seconds=self._retry_base_delay
        )


def _map_error(exc: genai_errors.APIError) -> AIProviderError:
    is_server_error = isinstance(exc, genai_errors.ServerError)
    is_rate_limited = isinstance(exc, genai_errors.ClientError) and getattr(exc, "code", None) == 429
    message = mask_secrets_in_text(str(exc))
    if is_server_error or is_rate_limited:
        return AIProviderTransientError(message)
    return AIProviderError(message)
