"""tqa.report.highlighter — Apply highlight colors to target .docx files.

Highlights are placed by TEXT SEARCH: for each finding that has a non-empty
snippet, the function scans the document's paragraphs linearly, finds the
first paragraph whose text contains the snippet, then maps the snippet's
character span onto the run(s) that cover it and sets their highlight color.

IMPORTANT design decisions
--------------------------
- ``finding.segment_index`` is NOT used to locate paragraphs.  Normalization
  (blank-paragraph removal, etc.) means indices into the in-memory
  ``tqa.models.Document`` may not align with raw paragraph positions in the
  on-disk file.  Text search is the only safe strategy.
- Only ``run.font.highlight_color`` is modified; run text is NEVER changed.
- Findings with an EMPTY snippet are skipped for docx highlighting; they
  appear only in the text reports (CSV / HTML).
- The original file is NEVER overwritten; the modified document is saved to
  a separate ``out_path``.
- If a category is missing from ``cfg.highlight_colors``, ``WD_COLOR_INDEX.YELLOW``
  is used as a safe fallback.
"""
from __future__ import annotations

from docx import Document as DocxDocument
from docx.enum.text import WD_COLOR_INDEX

from tqa.config import Config
from tqa.engine import QaResult
from tqa.models import Finding


def _color_for(finding: Finding, cfg: Config) -> WD_COLOR_INDEX:
    """Return the WD_COLOR_INDEX for *finding*'s category, with YELLOW fallback."""
    color_name = cfg.highlight_colors.get(finding.category.value, "YELLOW")
    try:
        return getattr(WD_COLOR_INDEX, color_name)
    except AttributeError:
        return WD_COLOR_INDEX.YELLOW


def _highlight_in_paragraph(paragraph, snippet: str, color: WD_COLOR_INDEX) -> bool:
    """Highlight all runs that overlap the first occurrence of *snippet*.

    Returns True when the snippet was found and at least one run was
    highlighted, False when the paragraph does not contain the snippet.

    Strategy
    --------
    Concatenate all run texts to produce a single string for the paragraph.
    Find the snippet's [start, end) byte span in that concatenated string.
    Then iterate the runs, tracking each run's [run_start, run_end) offset
    within the concatenated string.  Any run that overlaps [start, end) gets
    its highlight color set.  Whole covering runs are highlighted even if the
    snippet only partially overlaps a run — this is explicitly allowed by the
    specification.
    """
    full_text = "".join(run.text for run in paragraph.runs)
    idx = full_text.find(snippet)
    if idx == -1:
        return False

    span_start = idx
    span_end = idx + len(snippet)

    cursor = 0
    for run in paragraph.runs:
        run_start = cursor
        run_end = cursor + len(run.text)
        # Overlap check: run covers any part of [span_start, span_end)
        if run_start < span_end and run_end > span_start:
            run.font.highlight_color = color
        cursor = run_end

    return True


def write_highlighted(
    target_path: str,
    result: QaResult,
    out_path: str,
    cfg: Config,
) -> None:
    """Open *target_path*, apply highlight colors for all findings, save to *out_path*.

    The original file at *target_path* is never modified.

    For each finding:
    - If ``finding.snippet`` is non-empty: search for the snippet in the
      document's paragraphs (in order) and highlight the first match.
    - If ``finding.snippet`` is empty (paragraph-level finding): skip docx
      highlighting; these findings appear only in the CSV and HTML reports.
    """
    doc = DocxDocument(target_path)

    for finding in result.findings:
        if not finding.snippet:
            # Paragraph-level finding — no specific substring to highlight.
            # These findings are captured fully in the CSV/HTML reports.
            continue

        color = _color_for(finding, cfg)

        for paragraph in doc.paragraphs:
            if _highlight_in_paragraph(paragraph, finding.snippet, color):
                # Highlight only the first matching paragraph per finding.
                break

    doc.save(out_path)
