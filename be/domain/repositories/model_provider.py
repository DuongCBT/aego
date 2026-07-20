from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from domain.value_objects.ai import AIProviderName, MessageRole


@dataclass(slots=True, frozen=True)
class ChatMessage:
    role: MessageRole
    content: str


@dataclass(slots=True, frozen=True)
class CompletionRequest:
    system_prompt: str
    messages: list[ChatMessage] = field(default_factory=list)
    temperature: float = 0.2
    max_output_tokens: int | None = None
    json_response: bool = False


@dataclass(slots=True, frozen=True)
class CompletionResult:
    content: str
    provider: AIProviderName
    model: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


@dataclass(slots=True, frozen=True)
class CompletionChunk:
    delta: str


class ModelProvider(ABC):
    """The 'Interface để dễ thay đổi model': every AI capability service
    (ChatService, PolicyGeneratorService, ...) depends only on this
    abstraction, never on a concrete SDK (google-genai / openai /
    anthropic). Swapping the active model is a one-line settings change
    (config.settings.ai_provider) — see infrastructure/ai/provider_factory.py
    — with zero changes to application or domain code. Matches the explicit
    provider-independence requirement in docs/08-ai/01-ai-capabilities.md."""

    @property
    @abstractmethod
    def provider_name(self) -> AIProviderName: ...

    @abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResult: ...

    @abstractmethod
    def stream(self, request: CompletionRequest) -> AsyncIterator[CompletionChunk]:
        """Implementations are async generator functions
        (`async def stream(...): yield ...`)."""
