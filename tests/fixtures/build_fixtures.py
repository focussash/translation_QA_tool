"""Build all test fixtures for tests/io/.

Run this script directly to regenerate fixtures:
    python tests/fixtures/build_fixtures.py

Fixtures produced (all under tests/fixtures/):
  - sample.docx           — formatting (subscript, bold) + links + bookmarks
  - sample.pdf            — small text-based PDF
  - empty_scanned.pdf     — PDF with no extractable text (blank page)
  - glossary.csv          — CSV glossary with duplicate zh renderings
  - glossary.xlsx         — same content as .csv but XLSX
  - glossary.txt          — tab-separated version
"""
from __future__ import annotations

import csv
import os
from pathlib import Path

FIXTURES = Path(__file__).parent


# ---------------------------------------------------------------------------
# docx fixture
# ---------------------------------------------------------------------------

def build_docx() -> None:
    """Create sample.docx with formatting, links, and bookmarks."""
    import docx
    from docx import Document as DocxDocument
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.shared import Pt
    from docx.opc.constants import RELATIONSHIP_TYPE as RT

    doc = DocxDocument()

    # Paragraph 0: plain text for smoke-testing
    doc.add_paragraph("Hello world.")

    # Paragraph 1: bold run + subscript run ("The CO2 level")
    p1 = doc.add_paragraph()
    run_bold = p1.add_run("The ")
    run_bold.bold = True

    run_normal = p1.add_run("CO")
    # no special fmt

    run_sub = p1.add_run("2")
    run_sub.font.subscript = True

    run_end = p1.add_run(" level")

    # Paragraph 2: hyperlink paragraph
    # We'll build it using raw XML because python-docx doesn't expose hyperlinks well.
    # First add a plain paragraph to anchor it.
    p2 = doc.add_paragraph()

    # Add a bookmark (w:bookmarkStart / w:bookmarkEnd) for sec1
    # Add a paragraph with bookmark
    p3 = doc.add_paragraph()
    p3_elem = p3._element

    # bookmarkStart
    bk_start = OxmlElement("w:bookmarkStart")
    bk_start.set(qn("w:id"), "1")
    bk_start.set(qn("w:name"), "sec1")
    p3_elem.insert(0, bk_start)

    # add a run in paragraph 3
    run_bk = p3.add_run("Bookmarked section.")

    # bookmarkEnd
    bk_end = OxmlElement("w:bookmarkEnd")
    bk_end.set(qn("w:id"), "1")
    p3_elem.append(bk_end)

    # Now add an internal hyperlink in paragraph 2 pointing to bookmark sec1
    _add_internal_hyperlink(p2, anchor="sec1", text="Jump to sec1")

    # Paragraph 3: external hyperlink to https://example.com
    p4 = doc.add_paragraph()
    _add_external_hyperlink(doc, p4, url="https://example.com", text="Visit example.com")

    out = FIXTURES / "sample.docx"
    doc.save(str(out))
    print(f"Written: {out}")


def _add_internal_hyperlink(paragraph, anchor: str, text: str) -> None:
    """Add an internal hyperlink (w:hyperlink with w:anchor) to the paragraph."""
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), anchor)

    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    run.append(rPr)

    t = OxmlElement("w:t")
    t.text = text
    run.append(t)

    hyperlink.append(run)
    paragraph._element.append(hyperlink)


def _add_external_hyperlink(doc, paragraph, url: str, text: str) -> None:
    """Add an external hyperlink (w:hyperlink with r:id) to the paragraph."""
    from docx.oxml.ns import qn, nsmap
    from docx.oxml import OxmlElement

    # Add the relationship
    part = doc.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    run.append(rPr)

    t = OxmlElement("w:t")
    t.text = text
    run.append(t)

    hyperlink.append(run)
    paragraph._element.append(hyperlink)


# ---------------------------------------------------------------------------
# PDF fixtures
# ---------------------------------------------------------------------------

def build_text_pdf() -> None:
    """Create sample.pdf — a two-page text-based PDF with real extractable text.

    Each page maps to one paragraph when read by read_pdf (pages are joined with
    a blank line so that page boundaries become paragraph separators).
    """
    from fpdf import FPDF

    pdf = FPDF()

    # Page 1 — first paragraph
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "Hello from a text PDF.", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 10, "This is the second line of text.", new_x="LMARGIN", new_y="NEXT")

    # Page 2 — second paragraph (page break → blank line in read_pdf)
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "A new paragraph after a page break.", new_x="LMARGIN", new_y="NEXT")

    out = FIXTURES / "sample.pdf"
    pdf.output(str(out))
    print(f"Written: {out}")


def build_empty_pdf() -> None:
    """Create empty_scanned.pdf — a PDF with no extractable text."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    # Draw only a rectangle — no text layer
    pdf.set_draw_color(0, 0, 0)
    pdf.rect(10, 10, 190, 277)

    out = FIXTURES / "empty_scanned.pdf"
    pdf.output(str(out))
    print(f"Written: {out}")


# ---------------------------------------------------------------------------
# Glossary fixtures
# ---------------------------------------------------------------------------

def build_glossary_csv() -> None:
    """Create glossary.csv with a duplicate en term having two zh renderings."""
    out = FIXTURES / "glossary.csv"
    rows = [
        ("en", "zh"),
        ("server", "服务器"),
        ("server", "伺服器"),
        ("client", "客户端"),
        ("network", "网络"),
    ]
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)
    print(f"Written: {out}")


def build_glossary_xlsx() -> None:
    """Create glossary.xlsx with the same data as glossary.csv."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    rows = [
        ("en", "zh"),
        ("server", "服务器"),
        ("server", "伺服器"),
        ("client", "客户端"),
        ("network", "网络"),
    ]
    for row in rows:
        ws.append(row)

    out = FIXTURES / "glossary.xlsx"
    wb.save(str(out))
    print(f"Written: {out}")


def build_glossary_txt() -> None:
    """Create glossary.txt (tab-separated, no header) with same data."""
    out = FIXTURES / "glossary.txt"
    rows = [
        ("server", "服务器"),
        ("server", "伺服器"),
        ("client", "客户端"),
        ("network", "网络"),
    ]
    with out.open("w", encoding="utf-8") as f:
        for en, zh in rows:
            f.write(f"{en}\t{zh}\n")
    print(f"Written: {out}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    build_docx()
    build_text_pdf()
    build_empty_pdf()
    build_glossary_csv()
    build_glossary_xlsx()
    build_glossary_txt()
    print("All fixtures built.")


if __name__ == "__main__":
    main()
