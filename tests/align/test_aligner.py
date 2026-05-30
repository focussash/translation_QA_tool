"""Tests for tqa.align.aligner."""
from __future__ import annotations

from tqa.align.aligner import align
from tqa.config import Config
from tqa.models import Category, Document, Run, Segment, Severity


def _doc(texts: list[str]) -> Document:
    return Document(
        segments=[Segment(index=i, runs=[Run(text=t)]) for i, t in enumerate(texts)]
    )


def test_equal_counts_straight_1to1():
    cfg = Config.default()
    src = _doc(["a", "b", "c"])
    tgt = _doc(["x", "y", "z"])

    pairs, findings = align(src, tgt, cfg)

    assert len(pairs) == 3
    assert all(p.confidence == 1.0 for p in pairs)
    assert all(p.heuristic is False for p in pairs)
    assert findings == []


def test_unequal_strict_single_finding():
    cfg = Config.default()
    cfg.alignment_mode = "strict"
    src = _doc(["a", "b", "c"])
    tgt = _doc(["x", "y"])

    pairs, findings = align(src, tgt, cfg)

    assert pairs == []
    assert len(findings) == 1
    f = findings[0]
    assert f.category == Category.ALIGNMENT
    assert f.severity == Severity.HIGH
    assert "src=3" in f.message
    assert "tgt=2" in f.message


def test_unequal_fuzzy_anchored():
    cfg = Config.default()
    cfg.alignment_mode = "fuzzy"
    src = _doc(["Intro 2024", "middle text", "see ABC spec"])
    tgt = _doc(["概述 2024", "见 ABC 规范"])

    pairs, findings = align(src, tgt, cfg)

    # every returned pair is heuristic
    assert all(p.heuristic is True for p in pairs)
    assert all(p.confidence < 1.0 for p in pairs)

    # exactly one informational ALIGNMENT finding, severity LOW
    align_findings = [f for f in findings if f.category == Category.ALIGNMENT]
    assert len(align_findings) == 1
    assert align_findings[0].severity == Severity.LOW

    # anchored: src "2024" segment pairs with tgt "2024" segment
    matched = {(p.source.text, p.target.text) for p in pairs}
    assert ("Intro 2024", "概述 2024") in matched
    assert ("see ABC spec", "见 ABC 规范") in matched
