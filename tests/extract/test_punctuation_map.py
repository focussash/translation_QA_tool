"""Tests for tqa.extract.punctuation_map — required test vectors + edge cases."""
import pytest
from tqa.extract.punctuation_map import (
    EN_TO_ZH,
    is_fullwidth_expected_violation,
    paired_balance_errors,
)


# ---------------------------------------------------------------------------
# Required test vectors (spec-mandated)
# ---------------------------------------------------------------------------

def test_halfwidth_comma_between_cjk_flagged():
    result = is_fullwidth_expected_violation("他说,你好")
    assert len(result) > 0
    assert "," in result


def test_ascii_context_not_flagged():
    result = is_fullwidth_expected_violation("ASCII, fine")
    assert result == []


def test_unbalanced_open_paren():
    result = paired_balance_errors("（abc")
    assert len(result) > 0


def test_balanced_paren():
    result = paired_balance_errors("（abc）")
    assert result == []


# ---------------------------------------------------------------------------
# EN_TO_ZH mapping checks
# ---------------------------------------------------------------------------

def test_en_to_zh_has_required_keys():
    required = {".", ",", ";", ":", "?", "!", "(", ")", '"', "—", "..."}
    for k in required:
        assert k in EN_TO_ZH, f"Missing key: {k!r}"


def test_en_to_zh_values():
    assert EN_TO_ZH["."] == "。"
    assert EN_TO_ZH[","] == "，"
    assert EN_TO_ZH["?"] == "？"
    assert EN_TO_ZH["!"] == "！"
    assert EN_TO_ZH["("] == "（"
    assert EN_TO_ZH[")"] == "）"
    assert EN_TO_ZH[";"] == "；"
    assert EN_TO_ZH[":"] == "："
    assert EN_TO_ZH["—"] == "——"
    assert EN_TO_ZH["..."] == "……"


# ---------------------------------------------------------------------------
# is_fullwidth_expected_violation edge cases
# ---------------------------------------------------------------------------

def test_fullwidth_comma_not_flagged():
    result = is_fullwidth_expected_violation("他说，你好")
    assert result == []


def test_empty_string():
    assert is_fullwidth_expected_violation("") == []


def test_halfwidth_period_between_cjk():
    result = is_fullwidth_expected_violation("结束.开始")
    assert len(result) > 0
    assert "." in result


def test_halfwidth_question_between_cjk():
    result = is_fullwidth_expected_violation("真的?假的")
    assert len(result) > 0
    assert "?" in result


def test_no_cjk_context():
    # Half-width punctuation not surrounded by CJK
    result = is_fullwidth_expected_violation("hello, world")
    assert result == []


# ---------------------------------------------------------------------------
# paired_balance_errors edge cases
# ---------------------------------------------------------------------------

def test_balanced_square_brackets():
    result = paired_balance_errors("[abc]")
    assert result == []


def test_unbalanced_square_brackets():
    result = paired_balance_errors("[abc")
    assert len(result) > 0


def test_balanced_japanese_brackets():
    result = paired_balance_errors("「abc」")
    assert result == []


def test_unbalanced_japanese_brackets():
    result = paired_balance_errors("「abc")
    assert len(result) > 0


def test_balanced_book_title_marks():
    result = paired_balance_errors("《红楼梦》")
    assert result == []


def test_unbalanced_book_title_marks():
    result = paired_balance_errors("《红楼梦")
    assert len(result) > 0


def test_empty_string_no_errors():
    result = paired_balance_errors("")
    assert result == []


def test_multiple_balanced_pairs():
    result = paired_balance_errors("(abc) [def] （ghi）")
    assert result == []


def test_nested_different_pairs():
    result = paired_balance_errors("(abc [def])")
    assert result == []


def test_extra_close():
    result = paired_balance_errors("abc)")
    assert len(result) > 0
