"""Tests for tqa.extract.sentences — required test vectors + edge cases."""
import pytest
from tqa.extract.sentences import split_sentences_en, split_sentences_zh


# ---------------------------------------------------------------------------
# Required test vectors (spec-mandated)
# ---------------------------------------------------------------------------

def test_en_two_sentences():
    result = split_sentences_en("Hello world. Goodbye world!")
    assert len(result) == 2


def test_zh_two_sentences():
    result = split_sentences_zh("你好。再见！")
    assert len(result) == 2


def test_zh_content():
    result = split_sentences_zh("你好。再见！")
    # Both sentences should contain expected content (stripped, non-empty)
    assert any("你好" in s for s in result)
    assert any("再见" in s for s in result)


# ---------------------------------------------------------------------------
# EN sentences edge cases
# ---------------------------------------------------------------------------

def test_en_question_mark():
    result = split_sentences_en("Is this right? Yes it is.")
    assert len(result) == 2


def test_en_exclamation():
    result = split_sentences_en("Stop! Go ahead.")
    assert len(result) == 2


def test_en_empty_string():
    result = split_sentences_en("")
    assert result == []


def test_en_single_sentence_no_terminal():
    result = split_sentences_en("Hello world")
    assert len(result) == 1
    assert result[0].strip() == "Hello world"


def test_en_strips_whitespace():
    result = split_sentences_en("  Hello.   Goodbye.  ")
    assert all(s == s.strip() for s in result)
    assert all(len(s) > 0 for s in result)


def test_en_three_sentences():
    result = split_sentences_en("One. Two? Three!")
    assert len(result) == 3


# ---------------------------------------------------------------------------
# ZH sentences edge cases
# ---------------------------------------------------------------------------

def test_zh_empty_string():
    result = split_sentences_zh("")
    assert result == []


def test_zh_question_mark():
    result = split_sentences_zh("你好吗？很好。")
    assert len(result) == 2


def test_zh_single_sentence():
    result = split_sentences_zh("你好")
    assert len(result) == 1
    assert "你好" in result[0]


def test_zh_no_empty_items():
    result = split_sentences_zh("你好。再见！")
    assert all(len(s) > 0 for s in result)


def test_zh_strips_whitespace():
    result = split_sentences_zh("你好。 再见！")
    assert all(s == s.strip() for s in result)
