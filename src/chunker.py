"""Word-based text chunking with overlap and page provenance."""

from dataclasses import dataclass
from src.pdf_parser import PDFPageContent


@dataclass(frozen=True)
class TextChunk:
    """A single overlapping text chunk tied to its source PDF page."""

    chunk_id: int
    page_number: int
    text: str
    word_count: int


def chunk_pages(
    pages: list[PDFPageContent],
    chunk_size: int = 250,
    chunk_overlap: int = 50,
) -> list[TextChunk]:
    """Split extracted PDF pages into overlapping word chunks.

    Args:
        pages: List of PDFPageContent objects from pdf_parser.
        chunk_size: Maximum number of words per chunk (must be > 0).
        chunk_overlap: Number of overlapping words between consecutive chunks.

    Returns:
        Ordered list of TextChunk instances.

    Raises:
        ValueError: If chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and less than chunk_size.")

    chunks: list[TextChunk] = []
    step = chunk_size - chunk_overlap
    chunk_counter = 0

    for page in pages:
        words = page.text.split()
        if not words:
            continue

        start = 0
        while start < len(words):
            window = words[start : start + chunk_size]
            chunk_text = " ".join(window)
            chunks.append(
                TextChunk(
                    chunk_id=chunk_counter,
                    page_number=page.page_number,
                    text=chunk_text,
                    word_count=len(window),
                )
            )
            chunk_counter += 1
            if start + chunk_size >= len(words):
                break
            start += step

    return chunks
