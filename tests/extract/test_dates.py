"""Tests for tqa.extract.dates_extract — required test vectors + edge cases."""
import pytest
from tqa.extract.dates_extract import extract_dates, DateValue


# ---------------------------------------------------------------------------
# Required test vectors (spec-mandated)
# ---------------------------------------------------------------------------

def test_english_date():
    results = extract_dates("January 5, 2020")
    assert len(results) == 1
    assert results[0] == DateValue(year=2020, month=1, day=5)


def test_chinese_date():
    results = extract_dates("2020年1月5日")
    assert len(results) == 1
    assert results[0] == DateValue(year=2020, month=1, day=5)


def test_iso_date():
    results = extract_dates("2020-01-05")
    assert len(results) == 1
    assert results[0] == DateValue(year=2020, month=1, day=5)


def test_all_three_forms_equal():
    en = extract_dates("January 5, 2020")[0]
    zh = extract_dates("2020年1月5日")[0]
    iso = extract_dates("2020-01-05")[0]
    assert en == zh == iso


# ---------------------------------------------------------------------------
# Additional edge cases
# ---------------------------------------------------------------------------

def test_datevalue_frozen():
    dv = DateValue(year=2020, month=1, day=5)
    with pytest.raises(Exception):
        dv.year = 2021  # type: ignore[misc]


def test_empty_string():
    assert extract_dates("") == []


def test_no_date():
    assert extract_dates("No dates here") == []


def test_multiple_dates():
    results = extract_dates("From January 5, 2020 to 2021-03-15")
    assert len(results) == 2
    assert results[0] == DateValue(year=2020, month=1, day=5)
    assert results[1] == DateValue(year=2021, month=3, day=15)


def test_year_only_chinese():
    # "2020年" with no month/day — should produce partial or be skipped
    # We choose: partial match allowed; year=2020, month=None, day=None
    results = extract_dates("2020年")
    # Either returns nothing or a partial — implementation may choose
    # We just assert it doesn't crash
    for r in results:
        assert r.year == 2020


def test_datevalue_partial_none():
    dv = DateValue(year=2020, month=None, day=None)
    assert dv.year == 2020
    assert dv.month is None
    assert dv.day is None


# ---------------------------------------------------------------------------
# Fix 2 — determinism: month-year inputs must NOT fabricate a day
# ---------------------------------------------------------------------------

def test_month_year_no_day():
    """Bug: 'March 2020' fabricated today's day. Must return day=None."""
    results = extract_dates("March 2020")
    assert len(results) == 1, f"Expected 1 result, got {len(results)}: {results}"
    dv = results[0]
    assert dv.year == 2020
    assert dv.month == 3
    assert dv.day is None, (
        f"day must be None for month-year input, got {dv.day!r} "
        "(non-deterministic: fabricated from today's date)"
    )
