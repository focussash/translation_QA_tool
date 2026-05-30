"""Tests for tqa.checks.preserved.PreservedCheck."""
import pytest

from tqa.checks.base import SegmentCheck
from tqa.checks.preserved import PreservedCheck
from tqa.config import Config
from tqa.models import Category, Run, Segment, SegmentPair, Severity


def _make_pair(src: str, tgt: str, index: int = 0) -> SegmentPair:
    return SegmentPair(
        source=Segment(index=index, runs=[Run(src)]),
        target=Segment(index=index, runs=[Run(tgt)]),
    )


@pytest.fixture
def check() -> PreservedCheck:
    return PreservedCheck()


@pytest.fixture
def cfg() -> Config:
    return Config.default()


# ---------------------------------------------------------------------------
# Protocol conformance
# ---------------------------------------------------------------------------

def test_conforms_to_segment_check_protocol(check: PreservedCheck):
    assert isinstance(check, SegmentCheck)


def test_name_and_category(check: PreservedCheck):
    assert check.name == "preserved"
    assert check.category == Category.PRESERVED


def test_instantiable_no_args():
    c = PreservedCheck()
    assert c is not None


# ---------------------------------------------------------------------------
# Spec cases
# ---------------------------------------------------------------------------

def test_missing_caps_token_emits_finding(check: PreservedCheck, cfg: Config):
    """'uses NASA data' vs '使用航天局数据' — NASA missing → PRESERVED/MEDIUM finding."""
    pair = _make_pair("uses NASA data", "使用航天局数据")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.category == Category.PRESERVED for f in findings)
    assert all(f.severity == Severity.MEDIUM for f in findings)
    assert any(f.source_text == "NASA" for f in findings)


def test_caps_token_present_no_finding(check: PreservedCheck, cfg: Config):
    """'uses NASA data' vs '使用 NASA 数据' — NASA present → no findings."""
    pair = _make_pair("uses NASA data", "使用 NASA 数据")
    findings = check.run(pair, cfg)
    assert findings == []


def test_no_caps_tokens_no_findings(check: PreservedCheck, cfg: Config):
    """No ALL-CAPS tokens → no findings."""
    pair = _make_pair("simple text here", "简单的文本")
    findings = check.run(pair, cfg)
    assert findings == []


def test_whitelist_tokens_ignored(check: PreservedCheck, cfg: Config):
    """Tokens in default whitelist (I, A, OK) are not flagged even if missing."""
    pair = _make_pair("I think it is OK", "我认为没问题")
    findings = check.run(pair, cfg)
    # 'I', 'A' (not present but below min_len=2 for 'I'), 'OK' are whitelisted
    # None should appear as findings
    source_texts = [f.source_text for f in findings]
    assert "OK" not in source_texts
    assert "I" not in source_texts


def test_snippet_empty_source_text_set(check: PreservedCheck, cfg: Config):
    """Finding for a missing preserved token has snippet='' and source_text=token."""
    pair = _make_pair("contact NASA immediately", "立即联系")
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    for f in findings:
        assert f.snippet == ""
        assert f.source_text != ""


def test_segment_index_propagated(check: PreservedCheck, cfg: Config):
    pair = _make_pair("uses NASA data", "使用航天局数据", index=5)
    findings = check.run(pair, cfg)
    assert len(findings) >= 1
    assert all(f.segment_index == 5 for f in findings)


def test_multiple_caps_tokens_all_missing(check: PreservedCheck, cfg: Config):
    """Two ALL-CAPS tokens, both missing → two findings."""
    pair = _make_pair("Use NASA and ESA data", "使用航天局数据")
    findings = check.run(pair, cfg)
    source_texts = [f.source_text for f in findings]
    assert "NASA" in source_texts
    assert "ESA" in source_texts


def test_partial_preservation_only_missing_flagged(check: PreservedCheck, cfg: Config):
    """One token present, one missing → only missing flagged."""
    pair = _make_pair("Use NASA and ESA data", "使用NASA航天局数据")
    findings = check.run(pair, cfg)
    source_texts = [f.source_text for f in findings]
    assert "NASA" not in source_texts
    assert "ESA" in source_texts
