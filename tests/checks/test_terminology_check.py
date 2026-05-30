"""Tests for tqa.checks.terminology.TerminologyCheck (Mode A + Mode B)."""
from tqa.checks.base import DocumentCheck
from tqa.checks.terminology import TerminologyCheck
from tqa.config import Config
from tqa.models import Category, Document, Run, Segment, SegmentPair


def _seg(index: int, text: str) -> Segment:
    return Segment(index=index, runs=[Run(text=text)])


def _pair(index: int, source: str, target: str) -> SegmentPair:
    return SegmentPair(source=_seg(index, source), target=_seg(index, target))


def _doc(pairs: list[SegmentPair], which: str) -> Document:
    return Document(segments=[getattr(p, which) for p in pairs])


def _run(check: TerminologyCheck, pairs: list[SegmentPair], cfg: Config):
    return check.run(_doc(pairs, "source"), _doc(pairs, "target"), pairs, cfg)


def _write_glossary(tmp_path) -> str:
    path = tmp_path / "glossary.csv"
    path.write_text("en,zh\nserver,服务器\n", encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------------------
# Conformance
# ---------------------------------------------------------------------------

def test_terminology_check_is_a_document_check():
    assert isinstance(TerminologyCheck(), DocumentCheck)


def test_terminology_check_instantiable_no_args():
    TerminologyCheck()  # must not raise


# ---------------------------------------------------------------------------
# Mode A — glossary lookup
# ---------------------------------------------------------------------------

def test_mode_a_flags_missing_rendering(tmp_path):
    cfg = Config.default()
    cfg.glossary_path = _write_glossary(tmp_path)
    pairs = [_pair(0, "the server is down", "这个服务端宕机了")]

    findings = _run(TerminologyCheck(), pairs, cfg)

    term_findings = [f for f in findings if f.category is Category.TERMINOLOGY]
    assert len(term_findings) >= 1
    assert term_findings[0].source_text == "server"
    assert "服务器" in term_findings[0].message


def test_mode_a_no_finding_when_rendering_present(tmp_path):
    cfg = Config.default()
    cfg.glossary_path = _write_glossary(tmp_path)
    pairs = [_pair(0, "the server is down", "服务器宕机了")]

    findings = _run(TerminologyCheck(), pairs, cfg)

    assert findings == []


def test_mode_a_no_finding_when_term_absent_from_source(tmp_path):
    cfg = Config.default()
    cfg.glossary_path = _write_glossary(tmp_path)
    pairs = [_pair(0, "the network is down", "网络宕机了")]

    findings = _run(TerminologyCheck(), pairs, cfg)

    assert findings == []


# ---------------------------------------------------------------------------
# Mode B — repeated-source-text consistency
# ---------------------------------------------------------------------------

def test_mode_b_flags_inconsistent_repeats():
    cfg = Config.default()
    cfg.glossary_path = None
    pairs = [
        _pair(0, "Click Save.", "点击保存。"),
        _pair(1, "Click Save.", "单击保存。"),
    ]

    findings = _run(TerminologyCheck(), pairs, cfg)

    term_findings = [f for f in findings if f.category is Category.TERMINOLOGY]
    assert len(term_findings) == 1
    msg = term_findings[0].message
    assert "点击保存。" in msg
    assert "单击保存。" in msg


def test_mode_b_no_finding_for_consistent_repeats():
    cfg = Config.default()
    cfg.glossary_path = None
    pairs = [
        _pair(0, "Click Save.", "点击保存。"),
        _pair(1, "Click Save.", "点击保存。"),
    ]

    findings = _run(TerminologyCheck(), pairs, cfg)

    assert findings == []


def test_mode_b_no_finding_for_unique_sources():
    cfg = Config.default()
    cfg.glossary_path = None
    pairs = [
        _pair(0, "Click Save.", "点击保存。"),
        _pair(1, "Click Cancel.", "点击取消。"),
    ]

    findings = _run(TerminologyCheck(), pairs, cfg)

    assert findings == []
