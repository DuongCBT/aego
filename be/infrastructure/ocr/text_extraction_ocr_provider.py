from domain.repositories.ocr_provider import OcrProvider, OcrResult
from domain.repositories.text_extractor import TextExtractor

# Mirrors infrastructure/rag/text_extractor.py's supported set. Duplicated
# rather than imported because that module dispatches by raising
# RagUnsupportedFormatError, and this port needs a cheap synchronous
# supports() check before the async pipeline decides PENDING vs
# NOT_APPLICABLE.
_TEXT_NATIVE_EXTENSIONS = frozenset({"pdf", "docx", "html", "htm", "json", "csv", "md", "markdown", "txt"})

_ENGINE_NAME = "text-extraction"


class TextExtractionOcrProvider(OcrProvider):
    """For text-native documents (PDF/DOCX/HTML/JSON/CSV/MD/TXT), 'OCR' is
    really just Text Extraction (reusing the RAG module's TextExtractor
    port) - there is no image to recognize characters in."""

    def __init__(self, text_extractor: TextExtractor) -> None:
        self._extractor = text_extractor

    def supports(self, *, content_type: str | None, file_name: str) -> bool:
        extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
        return extension in _TEXT_NATIVE_EXTENSIONS

    async def extract_text(self, *, file_name: str, content_type: str | None, content: bytes) -> OcrResult:
        text = self._extractor.extract(file_name=file_name, content=content)
        return OcrResult(text=text, engine=_ENGINE_NAME)
