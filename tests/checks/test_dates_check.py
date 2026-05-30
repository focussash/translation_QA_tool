"""Tests for tqa.checks.dates.DatesCheck."""
import pytest

from tqa.checks.base import SegmentCheck
from tqa.checks.dates import DatesCheck, _fmt
from tqa.config import Config
from tqa.extract.dates_extract import DateValue
from tqa.models import Category, Run, Segment, SegmentPair, Severity


def _make_pair(src: str, tgt: str, index: int = 0) -> SegmentPair:
    return SegmentPair(
        source=Segment(index=index, runs=[Run(src)]),
        target=Segment(index=index, runs=[Run(tgt)]),
    )


@pytest.fixture
def check() -> DatesCheck:
    return DatesCheck()


@pytest.fixture
def cfg() -> Config:
    return Config.default()


# ---------------------------------------------------------------------------
# Protocol conformance
# ---------------------------------------------------------------------------

def test_conforms_to_segment_check_protocol(check: DatesCheck):
    assert isinstance(check, SegmentCheck)


def test_name_and_category(check: DatesCheck):
    assert check.name == "dates"
    assert check.category == Category.DATES


def test_instantiable_no_args():
    c = DatesCheck()
    assert c is not None


# ---------------------------------------------------------------------------
# Spec cases
# ---------------------------------------------------------------------------

def test_day_mismatch_emits_finding(check: DatesCheck, cfg: Config):
    """'on Jan 5, 2020' vs '在2020年1月6日' — day differs, must flag."""
    pair = _make_pair("on Jan 5, 2020", "在2020年1月6日")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.category == Category.DATES for f in findings)
    assert all(f.severity == Severity.HIGH for f in findings)


def test_same_date_different_format_no_finding(check: DatesCheck, cfg: Config):
    """'Jan 5, 2020' vs '2020年1月5日' — same value, different format → no findings."""
    pair = _make_pair("Jan 5, 2020", "2020年1月5日")
    findings = check.run(pair, cfg)
    assert findings == []


def test_no_dates_no_findings(check: DatesCheck, cfg: Config):
    """No dates in either side → no findings."""
    pair = _make_pair("hello world", "你好世界")
    findings = check.run(pair, cfg)
    assert findings == []


def test_missing_source_date_flagged(check: DatesCheck, cfg: Config):
    """Date in source not present in target → finding."""
    pair = _make_pair("Report dated 2021-03-15", "报告")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.category == Category.DATES for f in findings)


def test_extra_target_date_flagged(check: DatesCheck, cfg: Config):
    """Date in target not present in source → finding.

    Uses a target with a month+day date (not bare year) so the finding is
    expected after the bare-year exclusion fix.
    """
    pair = _make_pair("See the report", "见2023年3月15日报告")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1


def test_segment_index_propagated(check: DatesCheck, cfg: Config):
    pair = _make_pair("on Jan 5, 2020", "在2020年1月6日", index=3)
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.segment_index == 3 for f in findings)


# ---------------------------------------------------------------------------
# _fmt human-readable formatting
# ---------------------------------------------------------------------------

def test_fmt_full_date():
    assert _fmt(DateValue(2020, 1, 6)) == "2020-01-06"


def test_fmt_year_month_only():
    assert _fmt(DateValue(2020, 3, None)) == "2020-03"


def test_fmt_year_only():
    assert _fmt(DateValue(2020, None, None)) == "2020"


def test_fmt_zero_pads_single_digit_month_and_day():
    assert _fmt(DateValue(1999, 7, 4)) == "1999-07-04"


def test_day_mismatch_finding_contains_readable_date(check: DatesCheck, cfg: Config):
    """The day-mismatch vector (Jan 5 vs Jan 6) must produce a finding whose
    source_text is ISO-formatted (e.g. '2020-01-05'), not the old
    'month=1-day=5' style."""
    pair = _make_pair("on Jan 5, 2020", "在2020年1月6日")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    # At least one finding should reference the source date in readable form
    src_texts = [f.source_text for f in findings if f.source_text]
    assert any(t == "2020-01-05" for t in src_texts), (
        f"Expected '2020-01-05' in source_text values, got: {src_texts}"
    )


# ---------------------------------------------------------------------------
# Bare-year exclusion (Fix 1)
# ---------------------------------------------------------------------------

def test_bare_year_only_no_finding(check: DatesCheck, cfg: Config):
    """'Published in 2020.' vs '2020年发布。' — bare year only → no DATES finding.

    A Chinese bare-year token (2020年) produces DateValue(2020, None, None).
    The plain English '2020' produces NO DateValue at all.  The asymmetry used
    to cause a spurious 'target date 2020 has no counterpart in source' finding.
    After the fix, year-only DateValues are excluded from comparison entirely.
    """
    pair = _make_pair("Published in 2020.", "2020年发布。")
    findings = check.run(pair, cfg)
    assert findings == [], (
        f"Expected no DATES findings for bare-year pair, got: {findings}"
    )


def test_day_mismatch_still_flagged_after_bare_year_fix(check: DatesCheck, cfg: Config):
    """Regression: day-mismatch vector MUST still produce a finding after the
    bare-year exclusion is applied (the fix must not suppress real mismatches)."""
    pair = _make_pair("on Jan 5, 2020", "在2020年1月6日")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.category == Category.DATES for f in findings)


def test_same_date_different_format_still_no_finding_after_fix(check: DatesCheck, cfg: Config):
    """Regression: same date in different formats must still produce no findings."""
    pair = _make_pair("Jan 5, 2020", "2020年1月5日")
    findings = check.run(pair, cfg)
    assert findings == []
