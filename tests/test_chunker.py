"""Unit tests for text chunking."""

import pytest
from src.chunker import chunk_pages
from src.pdf_parser import PDFPageContent


def test_chunk_pages_creates_overlapping_chunks():
    words = [f"w{i}" for i in range(12)]
    pages = [PDFPageContent(page_number=1, text=" ".join(words), char_count=40)]

    chunks = chunk_pages(pages, chunk_size=5, chunk_overlap=2)

    assert len(chunks) == 4
    assert chunks[0].page_number == 1
    assert chunks[0].text == "w0 w1 w2 w3 w4"
    assert chunks[1].text == "w3 w4 w5 w6 w7"
    assert chunks[2].text == "w6 w7 w8 w9 w10"
    assert chunks[3].text == "w9 w10 w11"


def test_chunk_pages_skips_empty_pages():
    pages = [
        PDFPageContent(page_number=1, text="", char_count=0),
        PDFPageContent(page_number=2, text="hello world", char_count=11),
    ]
    chunks = chunk_pages(pages, chunk_size=10, chunk_overlap=2)
    assert len(chunks) == 1
    assert chunks[0].page_number == 2


def test_chunk_pages_invalid_params_raise():
    pages = [PDFPageContent(page_number=1, text="hello", char_count=5)]
    with pytest.raises(ValueError):
        chunk_pages(pages, chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError):
        chunk_pages(pages, chunk_size=5, chunk_overlap=5)
