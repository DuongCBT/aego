from collections.abc import AsyncIterator

from anthropic import (
    AnthropicError,
    APIConnectionError,
    APITimeoutError,
    AsyncAnthropic,
    InternalServerError,
    OverloadedError,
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
_TRANSIENT_ERRORS = (APIConnectionError, APITimeoutError, RateLimitError, InternalServerError, OverloadedError)
_DEFAULT_MAX_TOKENS = 4096


class ClaudeModelProvider(ModelProvider):
    def __init__(self, api_key: str, model: str, *, max_retry_attempts: int = 3, retry_base_delay: float = 0.5):
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model
        self._max_retry_attempts = max_retry_attempts
        self._retry_base_delay = retry_base_delay

    @property
    def provider_name(self) -> AIProviderName:
        return AIProviderName.CLAUDE

    async def complete(self, request: CompletionRequest) -> CompletionResult:
        async def _call() -> CompletionResult:
            try:
                response = await self._client.messages.create(
                    model=self._model,
                    system=request.system_prompt,
                    messages=_to_messages(request.messages),
                    max_tokens=request.max_output_tokens or _DEFAULT_MAX_TOKENS,
                    temperature=request.temperature,
                )
            except _TRANSIENT_ERRORS as exc:
                raise AIProviderTransientError(mask_secrets_in_text(str(exc))) from exc
            except AnthropicError as exc:
                raise AIProviderError(mask_secrets_in_text(str(exc))) from exc

            content = "".join(block.text for block in response.content if block.type == "text")
            usage = response.usage
            return CompletionResult(
                content=content,
                provider=AIProviderName.CLAUDE,
                model=self._model,
                prompt_tokens=usage.input_tokens if usage else None,
                completion_tokens=usage.output_tokens if usage else None,
            )

        return await with_retry(
            _call, max_attempts=self._max_retry_attempts, base_delay_seconds=self._retry_base_delay
        )

    async def stream(self, request: CompletionRequest) -> AsyncIterator[CompletionChunk]:
        try:
            async with self._client.messages.stream(
                model=self._model,
                system=request.system_prompt,
                messages=_to_messages(request.messages),
                max_tokens=request.max_output_tokens or _DEFAULT_MAX_TOKENS,
                temperature=request.temperature,
            ) as stream:
                async for text in stream.text_stream:
                    yield CompletionChunk(delta=text)
        except _TRANSIENT_ERRORS as exc:
            raise AIProviderTransientError(mask_secrets_in_text(str(exc))) from exc
        except AnthropicError as exc:
            raise AIProviderError(mask_secrets_in_text(str(exc))) from exc


def _to_messages(messages: list[ChatMessage]) -> list[dict[str, str]]:
    # Claude takes system prompt as a separate top-level param - SYSTEM-role
    # history entries have no home in the messages array and are dropped.
    return [
        {"role": _ROLE_MAP.get(m.role, "user"), "content": m.content}
        for m in messages
        if m.role != MessageRole.SYSTEM
    ]
