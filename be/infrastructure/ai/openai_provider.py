from collections.abc import AsyncIterator

from openai import (
    APIConnectionError,
    APITimeoutError,
    AsyncOpenAI,
    InternalServerError,
    OpenAIError,
    RateLimitError,
)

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

_ROLE_MAP = {MessageRole.USER: "user", MessageRole.ASSISTANT: "assistant"}
_TRANSIENT_ERRORS = (APIConnectionError, APITimeoutError, RateLimitError, InternalServerError)


class OpenAIModelProvider(ModelProvider):
    def __init__(self, api_key: str, model: str, *, max_retry_attempts: int = 3, retry_base_delay: float = 0.5):
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model
        self._max_retry_attempts = max_retry_attempts
        self._retry_base_delay = retry_base_delay

    @property
    def provider_name(self) -> AIProviderName:
        return AIProviderName.OPENAI

    async def complete(self, request: CompletionRequest) -> CompletionResult:
        async def _call() -> CompletionResult:
            try:
                response = await self._client.chat.completions.create(
                    model=self._model,
                    messages=_to_messages(request),
                    temperature=request.temperature,
                    max_tokens=request.max_output_tokens,
                    response_format={"type": "json_object"} if request.json_response else {"type": "text"},
                )
            except _TRANSIENT_ERRORS as exc:
                raise AIProviderTransientError(mask_secrets_in_text(str(exc))) from exc
            except OpenAIError as exc:
                raise AIProviderError(mask_secrets_in_text(str(exc))) from exc

            choice = response.choices[0]
            usage = response.usage
            return CompletionResult(
                content=choice.message.content or "",
                provider=AIProviderName.OPENAI,
                model=self._model,
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
            )

        return await with_retry(
            _call, max_attempts=self._max_retry_attempts, base_delay_seconds=self._retry_base_delay
        )

    async def stream(self, request: CompletionRequest) -> AsyncIterator[CompletionChunk]:
        try:
            stream = await self._client.chat.completions.create(
                model=self._model,
                messages=_to_messages(request),
                temperature=request.temperature,
                max_tokens=request.max_output_tokens,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield CompletionChunk(delta=delta)
        except _TRANSIENT_ERRORS as exc:
            raise AIProviderTransientError(mask_secrets_in_text(str(exc))) from exc
        except OpenAIError as exc:
            raise AIProviderError(mask_secrets_in_text(str(exc))) from exc


def _to_messages(request: CompletionRequest) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": request.system_prompt}]
    messages.extend(
        {"role": _ROLE_MAP.get(m.role, "user"), "content": m.content}
        for m in request.messages
        if m.role != MessageRole.SYSTEM
    )
    return messages
