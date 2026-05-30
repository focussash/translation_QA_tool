"""Tests for tqa.io.docx_reader."""
from __future__ import annotations

from pathlib import Path

import pytest

from tqa.io.docx_reader import read_docx
from tqa.models import Document, Segment, Run, RunFmt, Link

FIXTURES = Path(__file__).parent.parent / "fixtures"
SAMPLE_DOCX = FIXTURES / "sample.docx"


@pytest.fixture(scope="module", autouse=True)
def ensure_fixtures():
    """Generate fixtures if they don't exist yet."""
    if not SAMPLE_DOCX.exists():
        import sys
        sys.path.insert(0, str(FIXTURES.parent))
        from fixtures.build_fixtures import build_docx
        build_docx()


@pytest.fixture(scope="module")
def doc() -> Document:
    return read_docx(str(SAMPLE_DOCX))


class TestDocxBasicStructure:
    def test_returns_document(self, doc):
        assert isinstance(doc, Document)

    def test_source_type_is_docx(self, doc):
        assert doc.source_type == "docx"

    def test_has_multiple_segments(self, doc):
        assert len(doc.segments) >= 3

    def test_segment_indices_sequential(self, doc):
        for i, seg in enumerate(doc.segments):
            assert seg.index == i


class TestDocxFormatting:
    def test_bold_run_detected(self, doc):
        """The paragraph "The CO2 level" has a bold run "The "."""
        # Find the segment containing "CO"
        target_seg = None
        for seg in doc.segments:
            if "CO" in seg.text and "level" in seg.text:
                target_seg = seg
                break
        assert target_seg is not None, "Expected segment with 'CO2 level' not found"

        bold_runs = [r for r in target_seg.runs if r.fmt.bold]
        assert len(bold_runs) >= 1, "Expected at least one bold run"

    def test_subscript_run_detected(self, doc):
        """The '2' in 'CO2' should be a subscript run."""
        target_seg = None
        for seg in doc.segments:
            if "CO" in seg.text and "level" in seg.text:
                target_seg = seg
                break
        assert target_seg is not None, "Expected segment with 'CO2 level' not found"

        subscript_runs = [r for r in target_seg.runs if r.fmt.subscript]
        assert len(subscript_runs) >= 1, "Expected at least one subscript run"
        assert any(r.text == "2" and r.fmt.subscript for r in target_seg.runs), (
            "Run with text='2' and subscript=True not found"
        )

    def test_fmt_is_runfmt_instance(self, doc):
        for seg in doc.segments:
            for run in seg.runs:
                assert isinstance(run.fmt, RunFmt)

    def test_none_font_attrs_default_to_false(self, doc):
        """Runs without explicit font settings should have all fmt bools = False."""
        # Paragraph 0 is "Hello world." — all plain
        plain_seg = doc.segments[0]
        for run in plain_seg.runs:
            assert run.fmt.bold is False
            assert run.fmt.italic is False
            assert run.fmt.underline is False
            assert run.fmt.superscript is False
            assert run.fmt.subscript is False


class TestDocxLinks:
    def test_internal_link_detected(self, doc):
        """Paragraph with internal hyperlink to 'sec1' should produce a Link(is_internal=True)."""
        internal_links = []
        for seg in doc.segments:
            for lnk in seg.links:
                if lnk.is_internal:
                    internal_links.append(lnk)
        assert len(internal_links) >= 1, "No internal links found"
        targets = {lnk.target for lnk in internal_links}
        assert "sec1" in targets, f"Expected target='sec1', got {targets}"

    def test_internal_link_kind(self, doc):
        for seg in doc.segments:
            for lnk in seg.links:
                if lnk.is_internal:
                    assert lnk.kind == "internal"

    def test_external_link_detected(self, doc):
        """External hyperlink to https://example.com should be captured."""
        external_links = []
        for seg in doc.segments:
            for lnk in seg.links:
                if not lnk.is_internal:
                    external_links.append(lnk)
        assert len(external_links) >= 1, "No external links found"
        targets = {lnk.target for lnk in external_links}
        assert "https://example.com" in targets, f"Expected 'https://example.com', got {targets}"

    def test_external_link_kind(self, doc):
        for seg in doc.segments:
            for lnk in seg.links:
                if not lnk.is_internal:
                    assert lnk.kind == "hyperlink"

    def test_external_link_is_internal_false(self, doc):
        for seg in doc.segments:
            for lnk in seg.links:
                if lnk.target == "https://example.com":
                    assert lnk.is_internal is False


class TestDocxBookmarks:
    def test_bookmark_sec1_collected(self, doc):
        """Bookmark 'sec1' should appear in Document.bookmarks."""
        assert "sec1" in doc.bookmarks, f"bookmarks={doc.bookmarks}"

    def test_bookmarks_is_set(self, doc):
        assert isinstance(doc.bookmarks, set)
