"""Tests for tqa.llm.terminology_llm — Mode C placeholder."""
from tqa.llm.terminology_llm import LocalTermJudge, NullTermJudge


def test_null_term_judge_conforms_to_protocol():
    assert isinstance(NullTermJudge(), LocalTermJudge)


def test_null_term_judge_approves_everything():
    judge = NullTermJudge()
    assert judge.is_plausible("a", "b") is True
