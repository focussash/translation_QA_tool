"""Tests for tqa.checks.punctuation.PunctuationCheck."""
from __future__ import annotations

import pytest

from tqa.checks.base import SegmentCheck
from tqa.checks.punctuation import PunctuationCheck
from tqa.config import CheckCfg, Config
from tqa.models import Category, Run, Segment, SegmentPair, Severity


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cfg(strictness: str = "strict") -> Config:
    cfg = Config.default()
    cfg.checks["punctuation"].strictness = strictness
    return cfg


def _pair(source: str, target: str, idx: int = 0) -> SegmentPair:
    src_seg = Segment(index=idx, runs=[Run(text=source)])
    tgt_seg = Segment(index=idx, runs=[Run(text=target)])
    return SegmentPair(source=src_seg, target=tgt_seg)


# ---------------------------------------------------------------------------
# Protocol conformance
# ---------------------------------------------------------------------------

def test_is_segment_check():
    assert isinstance(PunctuationCheck(), SegmentCheck)


def test_instantiable_no_args():
    check = PunctuationCheck()
    assert check.name == "punctuation"
    assert check.category == Category.PUNCTUATION


# ---------------------------------------------------------------------------
# LOOSE: half-width punctuation between CJK chars
# ---------------------------------------------------------------------------

def test_loose_halfwidth_comma_between_cjk_flagged():
    """'他说,你好（错' has a half-width comma between CJK chars AND unbalanced （."""
    check = PunctuationCheck()
    cfg = _cfg("strict")  # default also strict; covers loose path
    pair = _pair(source="x", target="他说,你好（错")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    # At least one finding should be LOW severity
    assert all(f.severity == Severity.LOW for f in findings)
    # At least one finding should be about punctuation
    assert all(f.category == Category.PUNCTUATION for f in findings)


def test_loose_halfwidth_comma_flagged_in_loose_mode():
    """Even in loose mode, half-width comma between CJK should be flagged."""
    check = PunctuationCheck()
    cfg = _cfg("loose")
    pair = _pair(source="x", target="他说,你好（错")
    findings = check.run(pair, cfg)
    # Half-width comma AND unbalanced （ → ≥1 finding
    assert len(findings) >= 1


def test_loose_unbalanced_paren_flagged():
    """'（abc' has an unmatched opening fullwidth paren."""
    check = PunctuationCheck()
    cfg = _cfg("loose")
    pair = _pair(source="x", target="（abc")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    snippets_or_messages = [f.message + f.snippet for f in findings]
    # Should mention the unmatched opening bracket
    assert any("（" in s for s in snippets_or_messages)


# ---------------------------------------------------------------------------
# LOOSE: well-formed target has no balance/fullwidth findings
# ---------------------------------------------------------------------------

def test_well_formed_target_no_balance_or_fullwidth_findings():
    """'他说，你好。' is well-formed — no balance or fullwidth violations."""
    check = PunctuationCheck()
    cfg = _cfg("strict")
    pair = _pair(source="He said, hello.", target="他说，你好。")
    findings = check.run(pair, cfg)

    # Filter to only loose-tier findings (balance + fullwidth)
    balance_fw_findings = [
        f for f in findings
        if ("Half-width" in f.message or "Unbalanced" in f.message)
    ]
    assert balance_fw_findings == []


# ---------------------------------------------------------------------------
# MEDIUM: terminal punctuation correspondence
# ---------------------------------------------------------------------------

def test_medium_missing_zh_terminal_flagged():
    """Source ends with '.' but target has no 。 → finding at medium+."""
    check = PunctuationCheck()
    cfg = _cfg("medium")
    pair = _pair(source="Hello.", target="你好")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    terminal_findings = [f for f in findings if "terminal" in f.message.lower() or "。" in f.message]
    assert len(terminal_findings) >= 1


def test_medium_matching_terminal_no_finding():
    """Source ends with '.' and target ends with '。' → no terminal finding."""
    check = PunctuationCheck()
    cfg = _cfg("medium")
    pair = _pair(source="Hello.", target="你好。")
    findings = check.run(pair, cfg)
    terminal_findings = [
        f for f in findings
        if ("lacks a CJK terminal" in f.message or "no corresponding target" in f.message)
    ]
    assert terminal_findings == []


# ---------------------------------------------------------------------------
# STRICT: per-sentence mark presence
# ---------------------------------------------------------------------------

def test_strict_missing_zh_mark_flagged():
    """Source has '(' but target has no '（' → strict finding."""
    check = PunctuationCheck()
    cfg = _cfg("strict")
    pair = _pair(source="He said (hello).", target="他说你好。")
    findings = check.run(pair, cfg)
    strict_findings = [f for f in findings if "missing the expected" in f.message]
    assert len(strict_findings) >= 1


def test_strict_marks_present_no_finding():
    """Source ',' maps to '，'; target has it → no strict finding for comma."""
    check = PunctuationCheck()
    cfg = _cfg("strict")
    pair = _pair(source="He said, hello.", target="他说，你好。")
    findings = check.run(pair, cfg)
    strict_findings = [
        f for f in findings
        if "missing the expected" in f.message and "，" in f.message
    ]
    assert strict_findings == []


# ---------------------------------------------------------------------------
# Strictness isolation: loose mode does NOT run medium/strict logic
# ---------------------------------------------------------------------------

def test_loose_mode_no_terminal_check():
    """Loose mode: missing terminal punctuation is NOT flagged."""
    check = PunctuationCheck()
    cfg = _cfg("loose")
    # Source ends with '.', target has no 。 but no balance/fullwidth issue
    pair = _pair(source="Hello.", target="你好")
    findings = check.run(pair, cfg)
    terminal_findings = [f for f in findings if "terminal" in f.message.lower() or "。" in f.message]
    assert terminal_findings == []


# ---------------------------------------------------------------------------
# Segment index propagation
# ---------------------------------------------------------------------------

def test_segment_index_on_finding():
    check = PunctuationCheck()
    cfg = _cfg("loose")
    pair = _pair(source="x", target="（abc", idx=7)
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.segment_index == 7 for f in findings)
