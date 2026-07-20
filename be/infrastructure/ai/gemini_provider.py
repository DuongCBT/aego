from collections.abc import AsyncIterator

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from domain.exceptions.errors import AIProviderError, AIProviderTransientError
from domain.repositories.model_provider import (
    ChatMessage,
    CompletionChunk,
    CompletionRequest,
    CompletionResult,
    ModelProvider,
)
from domain.services.data_masking import mask_secrets_in_text
from domain.value_objects.ai import AIProviderName, MessageRole
from infrastructure.ai.retry import with_retry

_ROLE_MAP = {MessageRole.USER: "user", MessageRole.ASSISTANT: "model"}


class GeminiModelProvider(ModelProvider):
    def __init__(self, api_key: str, model: str, *, max_retry_attempts: int = 3, retry_base_delay: float = 0.5):
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._max_retry_attempts = max_retry_attempts
        self._retry_base_delay = retry_base_delay

    @property
    def provider_name(self) -> AIProviderName:
        return AIProviderName.GEMINI

    async def complete(self, request: CompletionRequest) -> CompletionResult:
        async def _call() -> CompletionResult:
            try:
                response = await self._client.aio.models.generate_content(
                    model=self._model,
                    contents=_to_contents(request.messages),
                    config=_build_config(request),
                )
            except genai_errors.APIError as exc:
                raise _map_error(exc) from exc

            usage = response.usage_metadata
            return CompletionResult(
                content=response.text or "",
                provider=AIProviderName.GEMINI,
                model=self._model,
                prompt_tokens=getattr(usage, "prompt_token_count", None),
                completion_tokens=getattr(usage, "candidates_token_count", None),
            )

        return await with_retry(
            _call, max_attempts=self._max_retry_attempts, base_delay_seconds=self._retry_base_delay
        )

    async def stream(self, request: CompletionRequest) -> AsyncIterator[CompletionChunk]:
        try:
            stream = await self._client.aio.models.generate_content_stream(
                model=self._model,
                contents=_to_contents(request.messages),
                config=_build_config(request),
            )
            async for chunk in stream:
                if chunk.text:
                    yield CompletionChunk(delta=chunk.text)
        except genai_errors.APIError as exc:
            raise _map_error(exc) from exc


def _build_config(request: CompletionRequest) -> genai_types.GenerateContentConfig:
    return genai_types.GenerateContentConfig(
        system_instruction=request.system_prompt,
        temperature=request.temperature,
        max_output_tokens=request.max_output_tokens,
        response_mime_type="application/json" if request.json_response else "text/plain",
    )


def _to_contents(messages: list[ChatMessage]) -> list[genai_types.Content]:
    return [
        genai_types.Content(role=_ROLE_MAP.get(m.role, "user"), parts=[genai_types.Part(text=m.content)])
        for m in messages
        if m.role != MessageRole.SYSTEM  # system goes through config.system_instruction instead
    ]


def _map_error(exc: genai_errors.APIError) -> AIProviderError:
    is_server_error = isinstance(exc, genai_errors.ServerError)
    is_rate_limited = isinstance(exc, genai_errors.ClientError) and getattr(exc, "code", None) == 429
    message = mask_secrets_in_text(str(exc))
    if is_server_error or is_rate_limited:
        return AIProviderTransientError(message)
    return AIProviderError(message)
