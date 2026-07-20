from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class OcrResult:
    text: str
    engine: str


class OcrProvider(ABC):
    """Port over OCR / text extraction. `supports` lets the caller decide
    NOT_APPLICABLE vs PENDING before attempting extraction (docs: OCR only
    makes sense for image/scanned content; text-native formats are handled
    by direct extraction, not OCR)."""

    @abstractmethod
    def supports(self, *, content_type: str | None, file_name: str) -> bool: ...

    @abstractmethod
    async def extract_text(self, *, file_name: str, content_type: str | None, content: bytes) -> OcrResult: ...
