import asyncio
import io

import pytesseract
from PIL import Image

from domain.exceptions.errors import FileOcrEngineUnavailableError
from domain.repositories.ocr_provider import OcrProvider, OcrResult

_IMAGE_EXTENSIONS = frozenset({"png", "jpg", "jpeg", "tiff", "tif", "bmp", "gif"})
_ENGINE_NAME = "tesseract"


class TesseractOcrProvider(OcrProvider):
    """Real OCR for image files via the Tesseract binary (through
    pytesseract). Requires the `tesseract` executable on PATH - if it is not
    installed, extract_text raises FileOcrEngineUnavailableError instead of
    silently returning empty text, so the caller marks the file version's
    OCR status FAILED with an honest error rather than a false COMPLETED."""

    def supports(self, *, content_type: str | None, file_name: str) -> bool:
        extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
        return extension in _IMAGE_EXTENSIONS

    async def extract_text(self, *, file_name: str, content_type: str | None, content: bytes) -> OcrResult:
        return await asyncio.to_thread(self._extract_sync, content)

    def _extract_sync(self, content: bytes) -> OcrResult:
        try:
            image = Image.open(io.BytesIO(content))
            text = pytesseract.image_to_string(image)
        except pytesseract.TesseractNotFoundError as exc:
            raise FileOcrEngineUnavailableError(
                "Tesseract binary not found on PATH; image OCR is unavailable in this environment"
            ) from exc
        return OcrResult(text=text, engine=_ENGINE_NAME)
