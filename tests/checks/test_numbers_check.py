"""Tests for tqa.checks.numbers.NumbersCheck."""
import pytest

from tqa.checks.base import SegmentCheck
from tqa.checks.numbers import NumbersCheck
from tqa.config import Config
from tqa.models import Category, Run, Segment, SegmentPair, Severity


def _make_pair(src: str, tgt: str, index: int = 0) -> SegmentPair:
    return SegmentPair(
        source=Segment(index=index, runs=[Run(src)]),
        target=Segment(index=index, runs=[Run(tgt)]),
    )


@pytest.fixture
def check() -> NumbersCheck:
    return NumbersCheck()


@pytest.fixture
def cfg() -> Config:
    return Config.default()


# ---------------------------------------------------------------------------
# Protocol conformance
# ---------------------------------------------------------------------------

def test_conforms_to_segment_check_protocol(check: NumbersCheck):
    assert isinstance(check, SegmentCheck)


def test_name_and_category(check: NumbersCheck):
    assert check.name == "numbers"
    assert check.category == Category.NUMBERS


def test_instantiable_no_args():
    c = NumbersCheck()
    assert c is not None


# ---------------------------------------------------------------------------
# Spec cases
# ---------------------------------------------------------------------------

def test_swapped_percentage_emits_finding(check: NumbersCheck, cfg: Config):
    """'increase of 25%' vs '增加了 52%' — value changed, must flag."""
    pair = _make_pair("increase of 25%", "增加了 52%")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.category == Category.NUMBERS for f in findings)
    assert all(f.severity == Severity.HIGH for f in findings)


def test_matching_percentage_no_finding(check: NumbersCheck, cfg: Config):
    """'25%' vs '25%' — identical numbers, no findings."""
    pair = _make_pair("25%", "25%")
    findings = check.run(pair, cfg)
    assert findings == []


def test_sign_dropped_emits_finding(check: NumbersCheck, cfg: Config):
    """'-3' vs '3' — sign dropped, must flag."""
    pair = _make_pair("-3", "3")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.severity == Severity.HIGH for f in findings)


def test_plus_minus_dropped_emits_finding(check: NumbersCheck, cfg: Config):
    """'±2' vs '2' — plus-minus dropped, must flag."""
    pair = _make_pair("±2", "2")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.severity == Severity.HIGH for f in findings)


def test_no_numbers_no_findings(check: NumbersCheck, cfg: Config):
    """No numeric content → no findings."""
    pair = _make_pair("hello world", "你好世界")
    findings = check.run(pair, cfg)
    assert findings == []


def test_missing_source_number_snippet_empty(check: NumbersCheck, cfg: Config):
    """When a source number is missing in target, snippet should be empty
    and source_text should carry the raw token."""
    pair = _make_pair("there are 3 items", "有些东西")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    missing = [f for f in findings if f.source_text != ""]
    assert any(f.snippet == "" for f in missing)


def test_extra_target_number_snippet_nonempty(check: NumbersCheck, cfg: Config):
    """When target has an extra number, snippet should carry the raw token."""
    pair = _make_pair("hello world", "有 5 个东西")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    extra = [f for f in findings if f.snippet != ""]
    assert len(extra) >= 1


def test_segment_index_propagated(check: NumbersCheck, cfg: Config):
    pair = _make_pair("value is 10", "值是 99", index=7)
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.segment_index == 7 for f in findings)


def test_multiple_numbers_all_preserved(check: NumbersCheck, cfg: Config):
    """Multiple numbers, all matching → no findings."""
    pair = _make_pair("From 10 to 20", "从10到20")
    findings = check.run(pair, cfg)
    assert findings == []
