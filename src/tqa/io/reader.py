"""tqa.io.reader — Dispatch document reading by file extension.

Public API:
    read_document(path: str) -> Document
    ScannedPdfError          — raised when a PDF has no extractable text
    UnsupportedFileError     — raised for extensions other than .docx / .pdf
"""
from __future__ import annotations

from pathlib import Path

from tqa.models import Document
from tqa.io.docx_reader import read_docx
from tqa.io.pdf_reader import read_pdf, ScannedPdfError  # re-exported for public API


class UnsupportedFileError(Exception):
    """Raised when the file extension is not supported (.docx or .pdf)."""


__all__ = ["read_document", "ScannedPdfError", "UnsupportedFileError"]


def read_document(path: str) -> Document:
    """Read a document from *path* and return a :class:`~tqa.models.Document`.

    Dispatches by file extension (case-insensitive):
      - ``.docx``  → :func:`tqa.io.docx_reader.read_docx`
      - ``.pdf``   → :func:`tqa.io.pdf_reader.read_pdf`
      - other      → :exc:`UnsupportedFileError`
    """
    suffix = Path(path).suffix.lower()

    if suffix == ".docx":
        return read_docx(path)
    elif suffix == ".pdf":
        return read_pdf(path)
    else:
        raise UnsupportedFileError(
            f"Unsupported file type {suffix!r}. Only .docx and .pdf are supported."
        )
