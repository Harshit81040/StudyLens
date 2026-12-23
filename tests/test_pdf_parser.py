"""Unit tests for PDF text extraction."""

import pymupdf
import pytest

from src.pdf_parser import extract_text_from_pdf


def _create_sample_pdf(pages_text: list[str]) -> bytes:
    """Create an in-memory PDF with one page per text entry."""
    doc = pymupdf.open()
    for text in pages_text:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_extract_text_from_valid_pdf():
    sample_bytes = _create_sample_pdf(
        ["Chapter 1: Neural Networks", "Backpropagation computes gradients."]
    )

    result = extract_text_from_pdf(sample_bytes, filename="notes.pdf")

    assert result.filename == "notes.pdf"
    assert result.total_pages == 2
    assert "Neural Networks" in result.pages[0].text
    assert "Backpropagation" in result.pages[1].text
    assert result.total_chars > 0
    assert "--- Page 1 ---" in result.full_text
    assert "--- Page 2 ---" in result.full_text


def test_extract_text_empty_bytes_raises():
    with pytest.raises(ValueError, match="empty"):
        extract_text_from_pdf(b"", filename="empty.pdf")


def test_extract_text_invalid_pdf_raises():
    with pytest.raises(ValueError, match="valid PDF"):
        extract_text_from_pdf(b"not a real pdf", filename="bad.pdf")
