"""Text Extraction (docs/08-ai/04-rag-design.md §6-7): dispatches by file
extension to the right extraction routine, returning plain text only - the
domain layer never sees a PDF/DOCX object. This is infrastructure because it
depends on concrete parsing SDKs (pypdf, python-docx, beautifulsoup4)."""

import csv
import io
import json

from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from domain.exceptions.errors import RagExtractionError, RagUnsupportedFormatError
from domain.repositories.text_extractor import TextExtractor

_PLAIN_TEXT_EXTENSIONS = {"md", "markdown", "txt"}


class DefaultTextExtractor(TextExtractor):
    """Thin adapter so application services can depend on the TextExtractor
    port instead of importing this module's functions directly."""

    def extract(self, *, file_name: str, content: bytes) -> str:
        return extract_text(file_name=file_name, content=content)


def extract_text(*, file_name: str, content: bytes) -> str:
    extension = _extension(file_name)

    if extension == "pdf":
        return _extract_pdf(content)
    if extension == "docx":
        return _extract_docx(content)
    if extension in ("html", "htm"):
        return _extract_html(content)
    if extension == "json":
        return _extract_json(content)
    if extension == "csv":
        return _extract_csv(content)
    if extension in _PLAIN_TEXT_EXTENSIONS:
        return _decode(content)

    raise RagUnsupportedFormatError(extension)


def _extension(file_name: str) -> str:
    return file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""


def _decode(content: bytes) -> str:
    return content.decode("utf-8", errors="replace")


def _extract_pdf(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
    except PdfReadError as exc:
        raise RagExtractionError(f"Could not parse PDF: {exc}") from exc
    return "\n\n".join(page for page in pages if page.strip())


def _extract_docx(content: bytes) -> str:
    try:
        document = DocxDocument(io.BytesIO(content))
    except Exception as exc:  # python-docx raises plain Exception/PackageNotFoundError on corrupt files
        raise RagExtractionError(f"Could not parse DOCX: {exc}") from exc
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


def _extract_html(content: bytes) -> str:
    soup = BeautifulSoup(_decode(content), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text(separator="\n\n", strip=True)


def _extract_json(content: bytes) -> str:
    try:
        data = json.loads(_decode(content))
    except json.JSONDecodeError as exc:
        raise RagExtractionError(f"Could not parse JSON: {exc}") from exc
    return json.dumps(data, indent=2, ensure_ascii=False)


def _extract_csv(content: bytes) -> str:
    reader = csv.reader(io.StringIO(_decode(content)))
    return "\n".join(", ".join(row) for row in reader)
