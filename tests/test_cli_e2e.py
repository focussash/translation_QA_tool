"""tests/test_cli_e2e.py — End-to-end CLI tests for SP-11.

Fixtures are built in-memory with python-docx via tmp_path.
Source: "The value is 25."  Target: "该值为 52。"  — clear number transposition.
"""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import pytest
from docx import Document as DocxDocument

from tqa.cli import main


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_source(path: Path) -> None:
    """Write a minimal source docx: one paragraph 'The value is 25.'"""
    doc = DocxDocument()
    doc.add_paragraph("The value is 25.")
    doc.save(str(path))


def _make_target(path: Path) -> None:
    """Write a minimal target docx: one paragraph '该值为 52。' (number swapped)."""
    doc = DocxDocument()
    doc.add_paragraph("该值为 52。")
    doc.save(str(path))


def _read_csv_rows(csv_path: Path) -> list[dict]:
    """Return all data rows from a CSV findings report as list of dicts."""
    with open(csv_path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# Main e2e test
# ---------------------------------------------------------------------------

def test_cli_e2e_basic(tmp_path):
    """Full end-to-end: returns 0 and writes all three output files."""
    src = tmp_path / "source.docx"
    tgt = tmp_path / "target.docx"
    out = tmp_path / "qa_out"

    _make_source(src)
    _make_target(tgt)

    rc = main([
        "--source", str(src),
        "--target", str(tgt),
        "--out", str(out),
    ])

    assert rc == 0

    highlighted = out / "target.highlighted.docx"
    html_report = out / "report.html"
    csv_report = out / "report.csv"

    assert highlighted.exists(), "highlighted docx must be written"
    assert html_report.exists(), "HTML report must be written"
    assert csv_report.exists(), "CSV report must be written"

    # At least one numbers finding in the CSV
    rows = _read_csv_rows(csv_report)
    categories = {r["category"] for r in rows}
    assert "numbers" in categories, (
        f"Expected a 'numbers' finding; got categories: {categories}"
    )


# ---------------------------------------------------------------------------
# --alignment-mode fuzzy accepted and runs
# ---------------------------------------------------------------------------

def test_cli_fuzzy_alignment(tmp_path):
    """--alignment-mode fuzzy is accepted; CLI returns 0."""
    src = tmp_path / "source.docx"
    tgt = tmp_path / "target.docx"
    out = tmp_path / "qa_out"

    _make_source(src)
    _make_target(tgt)

    rc = main([
        "--source", str(src),
        "--target", str(tgt),
        "--out", str(out),
        "--alignment-mode", "fuzzy",
    ])

    assert rc == 0
    assert (out / "report.csv").exists()


# ---------------------------------------------------------------------------
# --disable numbers suppresses numbers findings
# ---------------------------------------------------------------------------

def test_cli_disable_numbers(tmp_path):
    """--disable numbers must produce a CSV with no 'numbers' category rows."""
    src = tmp_path / "source.docx"
    tgt = tmp_path / "target.docx"
    out = tmp_path / "qa_out"

    _make_source(src)
    _make_target(tgt)

    rc = main([
        "--source", str(src),
        "--target", str(tgt),
        "--out", str(out),
        "--disable", "numbers",
    ])

    assert rc == 0
    rows = _read_csv_rows(out / "report.csv")
    categories = {r["category"] for r in rows}
    assert "numbers" not in categories, (
        f"'numbers' check was disabled but numbers findings appeared: {categories}"
    )


# ---------------------------------------------------------------------------
# Error handling: missing source file → exit 2
# ---------------------------------------------------------------------------

def test_cli_missing_source_returns_2(tmp_path):
    """A missing source file must return exit code 2, not raise."""
    tgt = tmp_path / "target.docx"
    _make_target(tgt)
    out = tmp_path / "qa_out"

    rc = main([
        "--source", str(tmp_path / "no_such_file.docx"),
        "--target", str(tgt),
        "--out", str(out),
    ])

    assert rc == 2


# ---------------------------------------------------------------------------
# Subprocess smoke: main.py --help exits 0 (supplements existing smoke test)
# ---------------------------------------------------------------------------

def test_main_py_help_exit0():
    """main.py --help exits 0 and contains 'usage'."""
    project_root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, str(project_root / "main.py"), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "usage" in result.stdout.lower()
