"""Tests for tqa.report — SP-10 outputs: CSV, HTML, highlighter, legend."""
from __future__ import annotations

import csv
import pathlib

import pytest
from docx import Document as DocxDocument
from docx.enum.text import WD_COLOR_INDEX

from tqa.config import Config
from tqa.engine import QaResult
from tqa.models import (
    Category,
    Document,
    Finding,
    Run,
    Segment,
    SegmentPair,
    Severity,
)
from tqa.report.csv_report import write_csv
from tqa.report.highlighter import write_highlighted
from tqa.report.html_report import write_html
from tqa.report.legend import legend_rows


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _make_finding(
    fid: str,
    category: Category,
    severity: Severity,
    message: str,
    snippet: str = "",
    segment_index: int = 0,
) -> Finding:
    f = Finding(
        category=category,
        severity=severity,
        segment_index=segment_index,
        message=message,
        source_text="source",
        target_text="target",
        snippet=snippet,
        confidence=0.95,
    )
    f.id = fid
    return f


def _make_result(findings: list[Finding]) -> QaResult:
    seg = Segment(index=0, runs=[Run("hello")])
    pair = SegmentPair(source=seg, target=seg)
    doc = Document(segments=[seg])
    summary = {"total": len(findings)}
    for f in findings:
        summary[f.category.value] = summary.get(f.category.value, 0) + 1
        summary[f.severity.value] = summary.get(f.severity.value, 0) + 1
    return QaResult(findings=findings, pairs=[pair], target_doc=doc, summary=summary)


# ---------------------------------------------------------------------------
# 1. CSV report
# ---------------------------------------------------------------------------

class TestCsvReport:
    def test_header_and_two_data_rows(self, tmp_path: pathlib.Path) -> None:
        findings = [
            _make_finding("F0001", Category.NUMBERS, Severity.HIGH, "missing number"),
            _make_finding("F0002", Category.DATES, Severity.LOW, "date mismatch"),
        ]
        result = _make_result(findings)
        out = tmp_path / "report.csv"
        write_csv(result, str(out))

        # Raw bytes must start with the UTF-8 BOM so Excel auto-detects encoding
        raw = out.read_bytes()
        assert raw[:3] == b"\xef\xbb\xbf", (
            f"Expected UTF-8 BOM as first 3 bytes, got: {raw[:3]!r}"
        )

        # Read with utf-8-sig so the BOM is stripped; the header cell must be
        # the plain string 'id', not '﻿id'
        with open(out, newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))

        # Exactly 1 header + 2 data rows
        assert len(rows) == 3

        # Header is exactly the 9 columns in the correct order
        assert rows[0] == [
            "id", "category", "severity", "segment_index",
            "source_text", "target_text", "snippet", "confidence", "message",
        ]

        # Data rows carry the expected id, category, and message values
        ids = {rows[1][0], rows[2][0]}
        assert "F0001" in ids
        assert "F0002" in ids

        categories = {rows[1][1], rows[2][1]}
        assert "numbers" in categories
        assert "dates" in categories

        messages = {rows[1][8], rows[2][8]}
        assert "missing number" in messages
        assert "date mismatch" in messages


# ---------------------------------------------------------------------------
# 2. HTML report
# ---------------------------------------------------------------------------

class TestHtmlReport:
    def test_contains_finding_ids(self, tmp_path: pathlib.Path) -> None:
        findings = [
            _make_finding("F0001", Category.NUMBERS, Severity.HIGH, "bad number"),
            _make_finding("F0002", Category.LINKS, Severity.MEDIUM, "broken link"),
        ]
        result = _make_result(findings)
        cfg = Config.default()
        out = tmp_path / "report.html"
        write_html(result, str(out), cfg)

        html = out.read_text(encoding="utf-8")

        # Both finding IDs appear in the output
        assert "F0001" in html
        assert "F0002" in html

    def test_contains_legend_label(self, tmp_path: pathlib.Path) -> None:
        findings = [_make_finding("F0001", Category.NUMBERS, Severity.HIGH, "x")]
        result = _make_result(findings)
        cfg = Config.default()
        out = tmp_path / "report.html"
        write_html(result, str(out), cfg)

        html = out.read_text(encoding="utf-8")

        # At least one human-readable legend label must appear
        assert "Numbers &amp; signs" in html or "Numbers & signs" in html

    def test_contains_summary_total(self, tmp_path: pathlib.Path) -> None:
        findings = [_make_finding("F0001", Category.NUMBERS, Severity.HIGH, "x")]
        result = _make_result(findings)
        cfg = Config.default()
        out = tmp_path / "report.html"
        write_html(result, str(out), cfg)

        html = out.read_text(encoding="utf-8")
        # summary["total"] == 1
        assert "total" in html

    def test_no_external_references(self, tmp_path: pathlib.Path) -> None:
        findings = [_make_finding("F0001", Category.NUMBERS, Severity.HIGH, "x")]
        result = _make_result(findings)
        cfg = Config.default()
        out = tmp_path / "report.html"
        write_html(result, str(out), cfg)

        html = out.read_text(encoding="utf-8")

        assert "http://" not in html
        assert "https://" not in html
        # No src= pointing to an external resource
        import re
        external_src = re.search(r'src\s*=\s*["\']https?://', html)
        assert external_src is None, f"Found external src reference: {external_src.group()}"

    def test_valid_html_structure(self, tmp_path: pathlib.Path) -> None:
        findings = [_make_finding("F0001", Category.NUMBERS, Severity.HIGH, "x")]
        result = _make_result(findings)
        cfg = Config.default()
        out = tmp_path / "report.html"
        write_html(result, str(out), cfg)

        html = out.read_text(encoding="utf-8")
        assert "<table" in html
        assert "</html>" in html


# ---------------------------------------------------------------------------
# 3. Highlighter
# ---------------------------------------------------------------------------

class TestHighlighter:
    def _make_docx_with_snippet(self, tmp_path: pathlib.Path) -> pathlib.Path:
        """Create a small .docx with a paragraph containing '52%'."""
        doc = DocxDocument()
        para = doc.add_paragraph()
        para.add_run("Overall efficiency: ")
        para.add_run("52%")
        para.add_run(" this year.")
        path = tmp_path / "original.docx"
        doc.save(str(path))
        return path

    def test_run_highlighted_and_text_unchanged(self, tmp_path: pathlib.Path) -> None:
        original = self._make_docx_with_snippet(tmp_path)

        finding = _make_finding(
            "F0001", Category.NUMBERS, Severity.HIGH,
            "number mismatch", snippet="52%",
        )
        result = _make_result([finding])
        out = tmp_path / "highlighted.docx"

        cfg = Config.default()
        write_highlighted(str(original), result, str(out), cfg)

        # Output file must exist
        assert out.exists()

        reopened = DocxDocument(str(out))
        para = reopened.paragraphs[0]
        full_text = "".join(r.text for r in para.runs)

        # Text must be unchanged
        assert "52%" in full_text
        assert full_text == "Overall efficiency: 52% this year."

        # The run containing "52%" must be highlighted YELLOW (numbers default)
        highlighted_runs = [
            r for r in para.runs
            if r.font.highlight_color == WD_COLOR_INDEX.YELLOW
        ]
        assert len(highlighted_runs) >= 1, "Expected at least one YELLOW-highlighted run"
        highlighted_text = "".join(r.text for r in highlighted_runs)
        assert "52%" in highlighted_text

    def test_original_file_untouched(self, tmp_path: pathlib.Path) -> None:
        original = self._make_docx_with_snippet(tmp_path)
        original_bytes = original.read_bytes()

        finding = _make_finding(
            "F0001", Category.NUMBERS, Severity.HIGH,
            "number mismatch", snippet="52%",
        )
        result = _make_result([finding])
        out = tmp_path / "highlighted.docx"
        cfg = Config.default()
        write_highlighted(str(original), result, str(out), cfg)

        # Original file bytes must be identical — it was not touched
        assert original.read_bytes() == original_bytes

    def test_empty_snippet_does_not_raise(self, tmp_path: pathlib.Path) -> None:
        """Findings without a snippet (paragraph-level) must be silently skipped."""
        original = self._make_docx_with_snippet(tmp_path)

        finding = _make_finding(
            "F0001", Category.ALIGNMENT, Severity.HIGH,
            "alignment issue", snippet="",  # empty snippet
        )
        result = _make_result([finding])
        out = tmp_path / "highlighted_empty.docx"
        cfg = Config.default()
        # Must not raise
        write_highlighted(str(original), result, str(out), cfg)
        assert out.exists()

        reopened = DocxDocument(str(out))
        para = reopened.paragraphs[0]
        # No run should have been highlighted
        for run in para.runs:
            assert run.font.highlight_color in (None, WD_COLOR_INDEX.AUTO)


# ---------------------------------------------------------------------------
# 4. Legend
# ---------------------------------------------------------------------------

class TestLegend:
    def test_returns_eight_rows(self) -> None:
        cfg = Config.default()
        rows = legend_rows(cfg)
        assert len(rows) == 8

    def test_all_category_values_covered(self) -> None:
        cfg = Config.default()
        rows = legend_rows(cfg)
        cat_values = {r[0] for r in rows}
        expected = {
            "numbers", "dates", "preserved", "terminology",
            "punctuation", "formatting", "links", "alignment",
        }
        assert cat_values == expected

    def test_all_labels_non_empty(self) -> None:
        cfg = Config.default()
        rows = legend_rows(cfg)
        for cat_value, color_name, label in rows:
            assert label, f"Empty label for category '{cat_value}'"

    def test_numbers_color_is_yellow(self) -> None:
        cfg = Config.default()
        rows = legend_rows(cfg)
        numbers_row = next(r for r in rows if r[0] == "numbers")
        assert numbers_row[1] == "YELLOW"

    def test_color_names_match_config(self) -> None:
        cfg = Config.default()
        rows = legend_rows(cfg)
        for cat_value, color_name, _label in rows:
            assert color_name == cfg.highlight_colors.get(cat_value, "YELLOW")
