from domain.repositories.ocr_provider import OcrProvider, OcrResult


class CompositeOcrProvider(OcrProvider):
    """Dispatches to the first delegate that supports the file (text
    extraction for native-text formats, Tesseract for images), so
    application services depend on a single OcrProvider regardless of file
    type."""

    def __init__(self, delegates: list[OcrProvider]) -> None:
        self._delegates = delegates

    def supports(self, *, content_type: str | None, file_name: str) -> bool:
        return any(d.supports(content_type=content_type, file_name=file_name) for d in self._delegates)

    async def extract_text(self, *, file_name: str, content_type: str | None, content: bytes) -> OcrResult:
        for delegate in self._delegates:
            if delegate.supports(content_type=content_type, file_name=file_name):
                return await delegate.extract_text(
                    file_name=file_name, content_type=content_type, content=content
                )
        raise ValueError(f"No OCR delegate supports file '{file_name}'")
