"""tqa.io.docx_reader — Read a .docx file into a tqa Document.

Public API:
    read_docx(path: str) -> Document
"""
from __future__ import annotations

from pathlib import Path

import docx
from docx.oxml.ns import qn

from tqa.models import Document, Segment, Run, RunFmt, Link


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def read_docx(path: str) -> Document:
    """Parse *path* (a .docx file) into a :class:`~tqa.models.Document`.

    Each non-empty paragraph becomes one :class:`~tqa.models.Segment`.
    Segments are indexed sequentially starting at 0.
    """
    doc_obj = docx.Document(path)
    segments: list[Segment] = []
    bookmarks: set[str] = set()

    # Collect all bookmarks from the entire document XML first
    body = doc_obj.element.body
    for bk in body.iter(qn("w:bookmarkStart")):
        name = bk.get(qn("w:name"))
        if name and not name.startswith("_"):  # skip internal Word bookmarks
            bookmarks.add(name)

    idx = 0
    for para in doc_obj.paragraphs:
        runs = _extract_runs(para)
        links = _extract_links(para, doc_obj)

        # Skip fully empty paragraphs (no text, no links)
        if not any(r.text for r in runs) and not links:
            continue

        segments.append(Segment(index=idx, runs=runs, links=links))
        idx += 1

    return Document(segments=segments, bookmarks=bookmarks, source_type="docx")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_runs(para) -> list[Run]:
    """Convert all w:r elements in *para* into Run objects (including inside hyperlinks)."""
    runs: list[Run] = []
    for elem in para._element.iter(qn("w:r")):
        text_parts = [t.text or "" for t in elem.iter(qn("w:t"))]
        text = "".join(text_parts)

        fmt = _fmt_from_run_elem(elem)
        runs.append(Run(text=text, fmt=fmt))

    return runs


def _fmt_from_run_elem(run_elem) -> RunFmt:
    """Build a RunFmt from the w:rPr child of a w:r element."""
    rPr = run_elem.find(qn("w:rPr"))
    if rPr is None:
        return RunFmt()

    def _bool(tag: str) -> bool:
        """Return True if *tag* exists under rPr and is not explicitly val="0"."""
        el = rPr.find(qn(tag))
        if el is None:
            return False
        val = el.get(qn("w:val"))
        # No attribute or val not "0"/"false" => truthy
        if val is None:
            return True
        return val.lower() not in ("0", "false")

    bold = _bool("w:b")
    italic = _bool("w:i")
    underline_el = rPr.find(qn("w:u"))
    if underline_el is not None:
        u_val = underline_el.get(qn("w:val"), "single")
        underline = u_val.lower() not in ("none", "0", "false")
    else:
        underline = False

    superscript = False
    subscript = False
    vert_align = rPr.find(qn("w:vertAlign"))
    if vert_align is not None:
        va_val = (vert_align.get(qn("w:val")) or "").lower()
        if va_val == "superscript":
            superscript = True
        elif va_val == "subscript":
            subscript = True

    return RunFmt(
        bold=bold,
        italic=italic,
        underline=underline,
        superscript=superscript,
        subscript=subscript,
    )


def _extract_links(para, doc_obj) -> list[Link]:
    """Find all w:hyperlink elements in *para* and return Link objects."""
    links: list[Link] = []
    for hl in para._element.iter(qn("w:hyperlink")):
        display_text = "".join(
            t.text or ""
            for t in hl.iter(qn("w:t"))
        )

        anchor = hl.get(qn("w:anchor"))
        if anchor is not None:
            # Internal link
            links.append(Link(
                kind="internal",
                display=display_text,
                target=anchor,
                is_internal=True,
            ))
        else:
            # Check for r:id (external relationship)
            r_id = hl.get(qn("r:id"))
            if r_id is not None:
                try:
                    url = doc_obj.part.rels[r_id].target_ref
                except (KeyError, AttributeError):
                    url = ""
                links.append(Link(
                    kind="hyperlink",
                    display=display_text,
                    target=url,
                    is_internal=False,
                ))

    return links
