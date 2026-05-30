"""Tests for tqa.checks.formatting.FormattingCheck."""
from __future__ import annotations

from tqa.checks.base import SegmentCheck
from tqa.checks.formatting import FormattingCheck
from tqa.config import Config
from tqa.models import Category, Run, RunFmt, Segment, SegmentPair, Severity


def _pair(src_runs: list[Run], tgt_runs: list[Run]) -> SegmentPair:
    return SegmentPair(
        source=Segment(index=0, runs=src_runs),
        target=Segment(index=0, runs=tgt_runs),
    )


def test_conforms_to_segmentcheck_protocol():
    check = FormattingCheck()
    assert isinstance(check, SegmentCheck)
    assert check.name == "formatting"
    assert check.category == Category.FORMATTING


def test_anchored_superscript_lost():
    """Anchor '2' present on both sides; superscript dropped in target."""
    cfg = Config.default()
    pair = _pair(
        src_runs=[Run("x"), Run("2", RunFmt(superscript=True))],
        tgt_runs=[Run("x"), Run("2")],
    )
    findings = FormattingCheck().run(pair, cfg)

    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]
    assert len(fmt_findings) >= 1
    anchored = [f for f in fmt_findings if f.snippet == "2"]
    assert len(anchored) >= 1
    assert "superscript" in anchored[0].message.lower()
    assert anchored[0].severity == Severity.MEDIUM
    assert anchored[0].segment_index == pair.target.index


def test_paragraph_level_bold_lost_no_anchor():
    """Bold present in source, absent in target, no shared anchor token."""
    cfg = Config.default()
    pair = _pair(
        src_runs=[Run("Important", RunFmt(bold=True)), Run(" note")],
        tgt_runs=[Run("重要说明")],
    )
    findings = FormattingCheck().run(pair, cfg)

    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]
    assert len(fmt_findings) >= 1
    para = [f for f in fmt_findings if f.snippet == ""]
    assert len(para) >= 1
    assert "bold" in para[0].message.lower()
    assert para[0].segment_index == pair.target.index


def test_no_difference_no_findings():
    cfg = Config.default()
    pair = _pair(
        src_runs=[Run("x"), Run("2", RunFmt(superscript=True))],
        tgt_runs=[Run("x"), Run("2", RunFmt(superscript=True))],
    )
    findings = FormattingCheck().run(pair, cfg)
    assert findings == []


def test_loose_strictness_paragraph_only():
    """Under loose strictness, only paragraph-level set comparison runs."""
    cfg = Config.default()
    cfg.checks["formatting"].strictness = "loose"
    pair = _pair(
        src_runs=[Run("x"), Run("2", RunFmt(superscript=True))],
        tgt_runs=[Run("x"), Run("2")],
    )
    findings = FormattingCheck().run(pair, cfg)

    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]
    assert len(fmt_findings) >= 1
    # Loose never pinpoints an anchor; all findings are paragraph-level.
    assert all(f.snippet == "" for f in fmt_findings)
    assert any("superscript" in f.message.lower() for f in fmt_findings)


def test_medium_prefers_anchored_over_paragraph_for_same_format():
    """When an anchor pinpoints a format, no duplicate paragraph finding."""
    cfg = Config.default()
    pair = _pair(
        src_runs=[Run("x"), Run("2", RunFmt(superscript=True))],
        tgt_runs=[Run("x"), Run("2")],
    )
    findings = FormattingCheck().run(pair, cfg)
    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]

    superscript_findings = [
        f for f in fmt_findings if "superscript" in f.message.lower()
    ]
    # Exactly one (anchored), not also a paragraph-level duplicate.
    assert len(superscript_findings) == 1
    assert superscript_findings[0].snippet == "2"


def test_added_format_in_target():
    """Format present in target but absent in source is also flagged."""
    cfg = Config.default()
    pair = _pair(
        src_runs=[Run("hello world")],
        tgt_runs=[Run("你好", RunFmt(italic=True)), Run("世界")],
    )
    findings = FormattingCheck().run(pair, cfg)
    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]
    assert any("italic" in f.message.lower() for f in fmt_findings)


def test_preserved_anchor_bold_mismatch():
    """A preserved ALL-CAPS anchor pinpoints a bold mismatch."""
    cfg = Config.default()
    pair = _pair(
        src_runs=[Run("See "), Run("HTTP", RunFmt(bold=True)), Run(" spec")],
        tgt_runs=[Run("参见 "), Run("HTTP"), Run(" 规范")],
    )
    findings = FormattingCheck().run(pair, cfg)
    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]
    anchored = [f for f in fmt_findings if f.snippet == "HTTP"]
    assert len(anchored) >= 1
    assert "bold" in anchored[0].message.lower()


def test_second_occurrence_superscript_lost():
    """Superscript on the SECOND occurrence of '2' is detected.

    Source: "x2 y2" — first '2' is normal, second '2' is superscript.
    Target: "x2 y2" — both '2' are normal.

    The anchor '2' appears twice.  The first occurrence matches (both normal),
    so the old first-occurrence-only logic would have produced no finding.
    The fix compares all occurrences positionally and must flag the second one.
    """
    cfg = Config.default()
    pair = _pair(
        # source: Run("x") Run("2") Run(" y") Run("2"[superscript])
        src_runs=[
            Run("x"),
            Run("2"),
            Run(" y"),
            Run("2", RunFmt(superscript=True)),
        ],
        # target: all normal — "x2 y2"
        tgt_runs=[
            Run("x"),
            Run("2"),
            Run(" y"),
            Run("2"),
        ],
    )
    findings = FormattingCheck().run(pair, cfg)
    fmt_findings = [f for f in findings if f.category == Category.FORMATTING]

    anchored = [f for f in fmt_findings if f.snippet == "2"]
    assert len(anchored) >= 1, (
        "Expected at least one anchored FORMATTING finding with snippet=='2' "
        "for the second occurrence whose superscript was dropped."
    )
    assert any("superscript" in f.message.lower() for f in anchored)
