"""Tests for tqa.io.reader dispatch logic."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from tqa.io.reader import read_document, ScannedPdfError, UnsupportedFileError
from tqa.models import Document, Segment, Run

FIXTURES = Path(__file__).parent.parent / "fixtures"
SAMPLE_DOCX = FIXTURES / "sample.docx"
SAMPLE_PDF = FIXTURES / "sample.pdf"


def _make_doc() -> Document:
    """Helper: a minimal Document for mocking."""
    return Document(segments=[Segment(index=0, runs=[Run(text="mock")])])


class TestReaderDispatch:
    def test_docx_dispatches_to_read_docx(self):
        """read_document('*.docx') calls read_docx."""
        with patch("tqa.io.reader.read_docx", return_value=_make_doc()) as mock_fn:
            result = read_document(str(SAMPLE_DOCX))
        mock_fn.assert_called_once_with(str(SAMPLE_DOCX))
        assert isinstance(result, Document)

    def test_pdf_dispatches_to_read_pdf(self):
        """read_document('*.pdf') calls read_pdf."""
        with patch("tqa.io.reader.read_pdf", return_value=_make_doc()) as mock_fn:
            result = read_document(str(SAMPLE_PDF))
        mock_fn.assert_called_once_with(str(SAMPLE_PDF))
        assert isinstance(result, Document)

    def test_unsupported_extension_raises(self):
        """read_document with unknown extension raises UnsupportedFileError."""
        with pytest.raises(UnsupportedFileError):
            read_document("something.txt")

    def test_unsupported_xml_raises(self):
        with pytest.raises(UnsupportedFileError):
            read_document("document.xml")

    def test_case_insensitive_extension_docx(self):
        """Extension matching should be case-insensitive."""
        with patch("tqa.io.reader.read_docx", return_value=_make_doc()) as mock_fn:
            read_document("DOCUMENT.DOCX")
        mock_fn.assert_called_once()

    def test_case_insensitive_extension_pdf(self):
        with patch("tqa.io.reader.read_pdf", return_value=_make_doc()) as mock_fn:
            read_document("DOCUMENT.PDF")
        mock_fn.assert_called_once()

    def test_real_docx_reads_successfully(self):
        """Integration: real docx fixture can be read end-to-end."""
        doc = read_document(str(SAMPLE_DOCX))
        assert isinstance(doc, Document)
        assert len(doc.segments) >= 1

    def test_real_pdf_reads_successfully(self):
        """Integration: real pdf fixture can be read end-to-end."""
        doc = read_document(str(SAMPLE_PDF))
        assert isinstance(doc, Document)
        assert len(doc.segments) >= 1
