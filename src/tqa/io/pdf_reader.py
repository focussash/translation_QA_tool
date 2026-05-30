"""tqa.io.pdf_reader — Read a .pdf file into a tqa Document.

Public API:
    read_pdf(path: str) -> Document

Raises:
    ScannedPdfError — if the PDF yields no extractable text (e.g. scanned image)
"""
from __future__ import annotations

import re

import pdfplumber

from tqa.models import Document, Segment, Run, RunFmt


class ScannedPdfError(Exception):
    """Raised when a PDF contains no extractable text (likely a scanned image)."""


def read_pdf(path: str) -> Document:
    """Parse *path* (a .pdf file) into a :class:`~tqa.models.Document`.

    Strategy:
    1. Extract all text from every page using pdfplumber.
    2. If the total extracted text is empty/whitespace → raise ScannedPdfError.
    3. Split into paragraphs by blank lines (a line that is completely empty).
    4. Return one Segment per paragraph, indexed sequentially.

    Run.fmt: PDF run-level formatting is intentionally not extracted (best-effort
    = none for PDF source).  Reliable formatting fidelity comes from .docx.
    Each paragraph is emitted as a single Run with default RunFmt (all False).
    """
    with pdfplumber.open(path) as pdf:
        page_texts: list[str] = []
        for page in pdf.pages:
            text = page.extract_text() or ""
            page_texts.append(text)

    # Join pages with a blank line so each page boundary acts as a paragraph break.
    full_text = "\n\n".join(page_texts)
    if not full_text.strip():
        raise ScannedPdfError(
            f"No extractable text found in {path!r}. "
            "The PDF may be a scanned image."
        )

    # Split full text into raw paragraph blocks by blank lines
    raw_paragraphs = _split_into_paragraphs(full_text)

    segments: list[Segment] = []
    for para_text in raw_paragraphs:
        para_text = para_text.strip()
        if not para_text:
            continue
        # Each paragraph becomes a single run with no formatting (PDF best-effort = none).
        runs = [Run(text=para_text, fmt=RunFmt())]
        segments.append(Segment(index=len(segments), runs=runs))

    # Reassign sequential indices in case empties were skipped
    for i, seg in enumerate(segments):
        seg.index = i

    return Document(segments=segments, bookmarks=set(), source_type="pdf")


def _split_into_paragraphs(text: str) -> list[str]:
    """Split *text* by blank lines into paragraph blocks."""
    # Normalize \r\n to \n, then split on one or more blank lines
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", text)
    return [b.strip() for b in blocks if b.strip()]
