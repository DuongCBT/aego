from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """The embedding counterpart to ModelProvider (domain/repositories/
    model_provider.py) - every RAG service depends only on this
    abstraction, never a concrete SDK. Anthropic/Claude has no embeddings
    API, so unlike chat completion this has exactly two adapters (OpenAI,
    Gemini) - see infrastructure/ai/embedding_provider_factory.py.

    dimension MUST equal config.settings.embedding_dimension (1536, fixed by
    rag_document_chunks.embedding VECTOR(1536) in V6__vector_store.sql).
    A provider/model combination that emits a different dimension cannot be
    used without a schema migration."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @property
    @abstractmethod
    def dimension(self) -> int: ...

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Batch embedding: returns one vector per input text, same order."""
