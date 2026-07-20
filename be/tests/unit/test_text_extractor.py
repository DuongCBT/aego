import io

import pytest
from docx import Document as DocxDocument

from domain.exceptions.errors import RagExtractionError, RagUnsupportedFormatError
from infrastructure.rag.text_extractor import DefaultTextExtractor, extract_text


def test_extract_txt():
    assert extract_text(file_name="notes.txt", content=b"Hello world") == "Hello world"


def test_extract_markdown():
    text = extract_text(file_name="readme.md", content=b"# Title\n\nBody text")
    assert "# Title" in text


def test_extract_json_reformats_pretty_printed():
    result = extract_text(file_name="data.json", content=b'{"a": 1, "b": [2, 3]}')
    assert '"a": 1' in result


def test_extract_invalid_json_raises():
    with pytest.raises(RagExtractionError):
        extract_text(file_name="data.json", content=b"{not valid json")


def test_extract_csv_joins_rows_with_commas():
    result = extract_text(file_name="table.csv", content=b"name,age\nAlice,30\nBob,25")
    assert result == "name, age\nAlice, 30\nBob, 25"


def test_extract_html_strips_tags_and_scripts():
    html = b"<html><body><script>evil()</script><h1>Title</h1><p>Body text</p></body></html>"
    result = extract_text(file_name="page.html", content=html)
    assert "evil()" not in result
    assert "Title" in result
    assert "Body text" in result


def test_extract_docx_round_trip():
    buffer = io.BytesIO()
    document = DocxDocument()
    document.add_paragraph("First paragraph of the policy.")
    document.add_paragraph("Second paragraph with more detail.")
    document.save(buffer)

    result = extract_text(file_name="policy.docx", content=buffer.getvalue())

    assert "First paragraph of the policy." in result
    assert "Second paragraph with more detail." in result


def test_extract_docx_corrupted_file_raises():
    with pytest.raises(RagExtractionError):
        extract_text(file_name="broken.docx", content=b"not a real docx file")


def test_extract_pdf_corrupted_file_raises():
    with pytest.raises(RagExtractionError):
        extract_text(file_name="broken.pdf", content=b"not a real pdf file")


def test_unsupported_extension_raises():
    with pytest.raises(RagUnsupportedFormatError):
        extract_text(file_name="video.mp4", content=b"binary")


def test_no_extension_raises_unsupported():
    with pytest.raises(RagUnsupportedFormatError):
        extract_text(file_name="README", content=b"text")


def test_default_text_extractor_adapter_delegates_to_extract_text():
    extractor = DefaultTextExtractor()
    assert extractor.extract(file_name="notes.txt", content=b"Adapter works") == "Adapter works"
