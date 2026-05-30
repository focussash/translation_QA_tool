"""Tests for tqa.io.pdf_reader."""
from __future__ import annotations

from pathlib import Path

import pytest

from tqa.io.pdf_reader import read_pdf, _split_into_paragraphs
from tqa.io.reader import ScannedPdfError
from tqa.models import Document, RunFmt

FIXTURES = Path(__file__).parent.parent / "fixtures"
SAMPLE_PDF = FIXTURES / "sample.pdf"
EMPTY_PDF = FIXTURES / "empty_scanned.pdf"


@pytest.fixture(scope="module", autouse=True)
def ensure_fixtures():
    """Regenerate PDF fixtures unconditionally to pick up fixture changes."""
    import sys
    sys.path.insert(0, str(FIXTURES.parent))
    from fixtures.build_fixtures import build_text_pdf, build_empty_pdf
    build_text_pdf()
    build_empty_pdf()


class TestPdfTextExtraction:
    def test_returns_document(self):
        doc = read_pdf(str(SAMPLE_PDF))
        assert isinstance(doc, Document)

    def test_source_type_is_pdf(self):
        doc = read_pdf(str(SAMPLE_PDF))
        assert doc.source_type == "pdf"

    def test_at_least_one_segment(self):
        doc = read_pdf(str(SAMPLE_PDF))
        assert len(doc.segments) >= 1

    def test_segment_contains_expected_words(self):
        doc = read_pdf(str(SAMPLE_PDF))
        all_text = " ".join(seg.text for seg in doc.segments)
        assert "Hello" in all_text, f"Expected 'Hello' in extracted text, got: {all_text!r}"
        assert "paragraph" in all_text.lower(), (
            f"Expected 'paragraph' in extracted text, got: {all_text!r}"
        )

    def test_segments_have_runs(self):
        doc = read_pdf(str(SAMPLE_PDF))
        for seg in doc.segments:
            assert len(seg.runs) >= 1

    def test_segment_text_matches_runs(self):
        doc = read_pdf(str(SAMPLE_PDF))
        for seg in doc.segments:
            assert seg.text == "".join(r.text for r in seg.runs)

    def test_segment_indices_sequential(self):
        doc = read_pdf(str(SAMPLE_PDF))
        for i, seg in enumerate(doc.segments):
            assert seg.index == i

    def test_bookmarks_empty(self):
        doc = read_pdf(str(SAMPLE_PDF))
        assert doc.bookmarks == set()

    def test_runs_have_default_fmt(self):
        """PDF run formatting is intentionally not extracted; all runs use default RunFmt."""
        doc = read_pdf(str(SAMPLE_PDF))
        for seg in doc.segments:
            for run in seg.runs:
                assert run.fmt == RunFmt(), (
                    f"Expected default RunFmt for PDF segment {seg.index}, got {run.fmt!r}"
                )


class TestPdfParagraphSegmentation:
    """Verify that multi-paragraph PDFs produce multiple Segments."""

    def test_two_page_pdf_yields_two_segments(self):
        """sample.pdf has two pages; read_pdf should return exactly 2 segments."""
        doc = read_pdf(str(SAMPLE_PDF))
        assert len(doc.segments) == 2, (
            f"Expected 2 segments from two-page PDF, got {len(doc.segments)}: "
            + str([seg.text for seg in doc.segments])
        )

    def test_first_segment_text(self):
        doc = read_pdf(str(SAMPLE_PDF))
        assert "Hello" in doc.segments[0].text

    def test_second_segment_text(self):
        doc = read_pdf(str(SAMPLE_PDF))
        assert "paragraph" in doc.segments[1].text.lower()


class TestSplitIntoParagraphs:
    """Direct unit tests for the paragraph-splitting helper."""

    def test_single_paragraph(self):
        result = _split_into_paragraphs("Line one.\nLine two.")
        assert result == ["Line one.\nLine two."]

    def test_two_paragraphs_blank_line(self):
        result = _split_into_paragraphs("First paragraph.\n\nSecond paragraph.")
        assert len(result) == 2
        assert result[0] == "First paragraph."
        assert result[1] == "Second paragraph."

    def test_three_paragraphs(self):
        result = _split_into_paragraphs("Para one.\n\nPara two.\n\nPara three.")
        assert len(result) == 3

    def test_blank_lines_with_whitespace(self):
        """A line with only spaces/tabs counts as a blank line separator."""
        result = _split_into_paragraphs("First.\n   \nSecond.")
        assert len(result) == 2

    def test_leading_trailing_blank_lines_ignored(self):
        result = _split_into_paragraphs("\n\nContent.\n\n")
        assert result == ["Content."]

    def test_windows_line_endings(self):
        result = _split_into_paragraphs("First.\r\n\r\nSecond.")
        assert len(result) == 2
        assert result[0] == "First."
        assert result[1] == "Second."

    def test_empty_string_returns_empty_list(self):
        assert _split_into_paragraphs("") == []

    def test_only_whitespace_returns_empty_list(self):
        assert _split_into_paragraphs("   \n\n  ") == []


class TestPdfScanned:
    def test_empty_pdf_raises_scanned_error(self):
        with pytest.raises(ScannedPdfError):
            read_pdf(str(EMPTY_PDF))
