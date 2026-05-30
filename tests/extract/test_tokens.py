"""Tests for tqa.extract.tokens — required test vectors + edge cases."""
import pytest
from tqa.extract.tokens import extract_preserved


# ---------------------------------------------------------------------------
# Required test vectors (spec-mandated)
# ---------------------------------------------------------------------------

def test_basic_preserved():
    result = extract_preserved("NASA and ISO9001 OK", 2, frozenset({"OK"}))
    assert result == ["NASA", "ISO9001"]


# ---------------------------------------------------------------------------
# Additional edge cases
# ---------------------------------------------------------------------------

def test_empty_string():
    assert extract_preserved("", 2, frozenset()) == []


def test_min_len_filter():
    # "A" is length 1, should be excluded when min_len=2
    result = extract_preserved("NASA A ISO", 2, frozenset())
    assert "A" not in result
    assert "NASA" in result
    assert "ISO" in result


def test_whitelist_exclusion():
    result = extract_preserved("NASA WHO UN", 2, frozenset({"NASA", "WHO"}))
    assert "NASA" not in result
    assert "WHO" not in result
    assert "UN" in result


def test_order_of_appearance():
    result = extract_preserved("ISO NASA WHO", 2, frozenset())
    assert result == ["ISO", "NASA", "WHO"]


def test_alphanumeric_code():
    result = extract_preserved("Version ISO9001 is here", 2, frozenset())
    assert "ISO9001" in result


def test_lowercase_not_included():
    result = extract_preserved("hello WORLD goodbye", 2, frozenset())
    assert result == ["WORLD"]


def test_mixed_case_not_included():
    # Mixed case like "Hello" should not be included
    result = extract_preserved("Hello NASA World", 2, frozenset())
    assert result == ["NASA"]


def test_min_len_3():
    # "OK" is len 2, excluded when min_len=3
    result = extract_preserved("NASA OK UN", 3, frozenset())
    assert "OK" not in result
    assert "NASA" in result
    assert "UN" not in result


def test_no_all_caps():
    result = extract_preserved("hello world", 2, frozenset())
    assert result == []
