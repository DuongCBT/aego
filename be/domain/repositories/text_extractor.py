from abc import ABC, abstractmethod


class TextExtractor(ABC):
    """Port over Text Extraction (docs/08-ai/04-rag-design.md §6-7). The
    application layer depends only on this interface, never on the concrete
    parsing SDKs in infrastructure/rag/text_extractor.py - same pattern as
    FileStorage/EmbeddingProvider."""

    @abstractmethod
    def extract(self, *, file_name: str, content: bytes) -> str: ...
