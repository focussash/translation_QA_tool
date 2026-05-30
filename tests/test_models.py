# tests/test_models.py
"""Tests for tqa.models data contracts (SP-1)."""
import pytest

from tqa.models import (
    Category,
    Document,
    Finding,
    Link,
    Run,
    RunFmt,
    Segment,
    SegmentPair,
    Severity,
)


# ---------------------------------------------------------------------------
# Segment.text property
# ---------------------------------------------------------------------------

def test_segment_text_concatenates_runs():
    seg = Segment(index=0, runs=[Run("Hello "), Run("world")])
    assert seg.text == "Hello world"


def test_segment_text_empty_runs():
    seg = Segment(index=0, runs=[])
    assert seg.text == ""


# ---------------------------------------------------------------------------
# RunFmt: frozen (hashable, immutable)
# ---------------------------------------------------------------------------

def test_runfmt_is_hashable():
    fmt = RunFmt(bold=True)
    assert isinstance(hash(fmt), int)


def test_runfmt_default_is_hashable():
    assert isinstance(hash(RunFmt()), int)


def test_runfmt_is_frozen_raises_on_assignment():
    fmt = RunFmt(bold=True)
    with pytest.raises((AttributeError, TypeError)):
        fmt.bold = False  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Finding defaults
# ---------------------------------------------------------------------------

def test_finding_defaults():
    f = Finding(
        category=Category.NUMBERS,
        severity=Severity.HIGH,
        segment_index=3,
        message="x",
    )
    assert f.confidence == 1.0
    assert f.id == ""
    assert f.snippet == ""
    assert f.source_text == ""
    assert f.target_text == ""


# ---------------------------------------------------------------------------
# SegmentPair defaults
# ---------------------------------------------------------------------------

def test_segment_pair_defaults():
    src = Segment(index=0, runs=[Run("source")])
    tgt = Segment(index=0, runs=[Run("目标")])
    pair = SegmentPair(source=src, target=tgt)
    assert pair.confidence == 1.0
    assert pair.heuristic is False
