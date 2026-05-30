"""Tests for tqa.engine — pipeline orchestration."""
from __future__ import annotations

from tqa.config import Config
from tqa.engine import QaResult, run_checks, run_qa
from tqa.models import Document, Run, Segment


def _doc(texts: list[str]) -> Document:
    """Build a Document of one-Run segments from a list of strings."""
    segments = [
        Segment(index=i, runs=[Run(text=t)])
        for i, t in enumerate(texts)
    ]
    return Document(segments=segments)


def test_aggregation_ids_and_summary() -> None:
    # Pair 0: source has "25" but target drops it -> exactly ONE numbers
    # finding (source number missing; no extra target number to double-count).
    # Pair 1: source has "NASA" but target localizes it -> ONE preserved finding.
    src = _doc(["The value is 25.", "Uses NASA data."])
    tgt = _doc(["该值已说明。", "使用航天局数据。"])

    cfg = Config.default()
    # Leave only numbers + preserved enabled.
    for name in ("punctuation", "formatting", "links", "terminology", "dates"):
        cfg.checks[name].enabled = False

    result = run_checks(src, tgt, cfg)

    assert isinstance(result, QaResult)
    assert len(result.findings) == 2

    # Unique, sequential, zero-padded ids in collection order.
    ids = [f.id for f in result.findings]
    assert ids == ["F0001", "F0002"]

    summary = result.summary
    assert summary["total"] == 2
    assert summary["numbers"] == 1
    assert summary["preserved"] == 1
    assert summary["high"] == 1
    assert summary["medium"] == 1


def test_strict_misalignment_skips_per_pair_checks() -> None:
    # 3 source segments vs 2 target; built so per-pair checks WOULD fire
    # (number mismatches) if they had run.
    src = _doc(["Value 10.", "Value 20.", "Value 30."])
    tgt = _doc(["值 99。", "值 88。"])

    cfg = Config.default()
    cfg.alignment_mode = "strict"
    # All checks enabled (defaults).

    result = run_checks(src, tgt, cfg)

    assert result.pairs == []
    assert len(result.findings) == 1
    only = result.findings[0]
    assert only.category.value == "alignment"
    assert only.severity.value == "high"
    assert result.summary["alignment"] == 1
    assert result.summary["total"] == 1


def test_run_qa_end_to_end() -> None:
    import os

    fixture = os.path.join(
        os.path.dirname(__file__), "fixtures", "sample.docx"
    )
    cfg = Config.default()

    result = run_qa(fixture, fixture, cfg)

    assert isinstance(result, QaResult)
    assert isinstance(result.summary, dict)
    assert result.summary["total"] == len(result.findings)
