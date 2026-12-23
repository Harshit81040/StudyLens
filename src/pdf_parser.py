"""PDF text extraction utilities using PyMuPDF."""

from dataclasses import dataclass
import pymupdf


@dataclass(frozen=True)
class PDFPageContent:
    """Extracted text and metadata for a single PDF page."""

    page_number: int
    text: str
    char_count: int


@dataclass(frozen=True)
class PDFExtractionResult:
    """Structured result of extracting text from an entire PDF document."""

    filename: str
    total_pages: int
    pages: list[PDFPageContent]
    full_text: str
    total_chars: int


def extract_text_from_pdf(
    file_bytes: bytes, filename: str = "uploaded.pdf"
) -> PDFExtractionResult:
    """Extract clean text page-by-page from raw PDF bytes.

    Args:
        file_bytes: Raw bytes of the uploaded PDF file.
        filename: Original filename for display and metadata.

    Returns:
        PDFExtractionResult containing per-page and combined text.

    Raises:
        ValueError: If file_bytes is empty or cannot be parsed as a PDF.
    """
    if not file_bytes:
        raise ValueError("Uploaded PDF file is empty.")

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not open '{filename}' as a valid PDF.") from exc

    pages: list[PDFPageContent] = []
    try:
        for idx, page in enumerate(doc, start=1):
            raw_text = page.get_text("text") or ""
            cleaned_text = raw_text.strip()
            pages.append(
                PDFPageContent(
                    page_number=idx,
                    text=cleaned_text,
                    char_count=len(cleaned_text),
                )
            )
    finally:
        doc.close()

    full_text = "\n\n".join(
        f"--- Page {p.page_number} ---\n{p.text}" for p in pages if p.text
    )
    total_chars = sum(p.char_count for p in pages)

    return PDFExtractionResult(
        filename=filename,
        total_pages=len(pages),
        pages=pages,
        full_text=full_text,
        total_chars=total_chars,
    )
