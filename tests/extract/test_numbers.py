"""Tests for tqa.extract.numbers_extract — required test vectors + edge cases."""
import pytest
from tqa.extract.numbers_extract import extract_numbers, NumToken


# ---------------------------------------------------------------------------
# Required test vectors (spec-mandated)
# ---------------------------------------------------------------------------

def test_thousands_separator():
    tokens = extract_numbers("1,000")
    assert len(tokens) == 1
    assert tokens[0].value == 1000.0
    assert tokens[0].sign == 0
    assert not tokens[0].is_plus_minus


def test_negative_and_plus_minus():
    tokens = extract_numbers("-3 and ±2")
    assert len(tokens) == 2

    neg = tokens[0]
    assert neg.value == 3.0
    assert neg.sign == -1
    assert not neg.is_plus_minus

    pm = tokens[1]
    assert pm.value == 2.0
    assert pm.sign == 0
    assert pm.is_plus_minus


def test_chinese_numeral():
    tokens = extract_numbers("三千")
    assert len(tokens) == 1
    assert tokens[0].value == 3000.0


def test_range_percentage():
    tokens = extract_numbers("3–5%")
    assert len(tokens) == 2
    assert tokens[0].value == 3.0
    assert tokens[1].value == 5.0


def test_scientific_notation():
    tokens = extract_numbers("1.2e3")
    assert len(tokens) == 1
    assert tokens[0].value == pytest.approx(1200.0)


# ---------------------------------------------------------------------------
# Additional edge cases
# ---------------------------------------------------------------------------

def test_plain_integer():
    tokens = extract_numbers("42")
    assert len(tokens) == 1
    assert tokens[0].value == 42.0
    assert tokens[0].sign == 0


def test_decimal():
    tokens = extract_numbers("3.14")
    assert len(tokens) == 1
    assert tokens[0].value == pytest.approx(3.14)


def test_percentage():
    tokens = extract_numbers("12.5%")
    assert len(tokens) == 1
    assert tokens[0].value == pytest.approx(12.5)


def test_dash_range():
    tokens = extract_numbers("3-5")
    assert len(tokens) == 2
    assert tokens[0].value == 3.0
    assert tokens[1].value == 5.0


def test_numtoken_is_frozen():
    t = NumToken(value=1.0, sign=0, is_plus_minus=False, raw="1")
    with pytest.raises(Exception):
        t.value = 2.0  # type: ignore[misc]


def test_empty_string():
    assert extract_numbers("") == []


def test_no_numbers():
    assert extract_numbers("hello world") == []


def test_raw_field_preserved():
    tokens = extract_numbers("1,000")
    assert "1,000" in tokens[0].raw or tokens[0].raw == "1,000"


# ---------------------------------------------------------------------------
# Fix 1 regression tests — bare integers ≥4 digits must NOT be split
# ---------------------------------------------------------------------------

def test_bare_integer_2020():
    """Bug: '2020' was parsed as [202.0, 0.0]. Must be one token = 2020.0."""
    tokens = extract_numbers("2020")
    assert len(tokens) == 1, f"Expected 1 token, got {len(tokens)}: {tokens}"
    assert tokens[0].value == 2020.0


def test_bare_integer_3000():
    """Bug: '3000' was parsed as [300.0, 0.0]. Must be one token = 3000.0."""
    tokens = extract_numbers("3000")
    assert len(tokens) == 1, f"Expected 1 token, got {len(tokens)}: {tokens}"
    assert tokens[0].value == 3000.0


def test_bare_integer_10000():
    """Bug: '10000' was split. Must be one token = 10000.0."""
    tokens = extract_numbers("10000")
    assert len(tokens) == 1, f"Expected 1 token, got {len(tokens)}: {tokens}"
    assert tokens[0].value == 10000.0


def test_range_4digit_en_dash():
    """Bug: '2000–3000' yielded three tokens instead of two. Must be [2000.0, 3000.0]."""
    tokens = extract_numbers("2000–3000")  # en-dash
    assert len(tokens) == 2, f"Expected 2 tokens, got {len(tokens)}: {tokens}"
    assert tokens[0].value == 2000.0
    assert tokens[1].value == 3000.0


def test_comma_thousands_1000_still_works():
    """Regression: '1,000' must still parse as 1000.0 after the regex fix."""
    tokens = extract_numbers("1,000")
    assert len(tokens) == 1
    assert tokens[0].value == 1000.0


def test_comma_thousands_1000000_still_works():
    """Regression: '1,000,000' must still parse as 1000000.0 after the regex fix."""
    tokens = extract_numbers("1,000,000")
    assert len(tokens) == 1
    assert tokens[0].value == 1000000.0
