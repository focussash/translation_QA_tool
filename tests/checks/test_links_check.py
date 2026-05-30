"""Tests for tqa.checks.links.LinksCheck."""
from __future__ import annotations

import pytest

from tqa.checks.base import DocumentCheck
from tqa.checks.links import LinksCheck
from tqa.config import Config
from tqa.models import Category, Document, Link, Run, Segment, SegmentPair, Severity


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cfg() -> Config:
    return Config.default()


def _segment(index: int, text: str = "", links: list[Link] | None = None) -> Segment:
    return Segment(index=index, runs=[Run(text=text)], links=links or [])


def _doc(segments: list[Segment], bookmarks: set[str] | None = None) -> Document:
    return Document(segments=segments, bookmarks=bookmarks or set())


def _ext_link(url: str, display: str = "link") -> Link:
    return Link(kind="hyperlink", display=display, target=url, is_internal=False)


def _int_link(target: str, display: str = "see") -> Link:
    return Link(kind="internal", display=display, target=target, is_internal=True)


# ---------------------------------------------------------------------------
# Protocol conformance
# ---------------------------------------------------------------------------

def test_is_document_check():
    assert isinstance(LinksCheck(), DocumentCheck)


def test_instantiable_no_args():
    check = LinksCheck()
    assert check.name == "links"
    assert check.category == Category.LINKS


# ---------------------------------------------------------------------------
# Broken internal links
# ---------------------------------------------------------------------------

def test_broken_internal_link_flagged():
    """Internal link targeting 'sec9' when bookmarks only has 'sec1' → finding."""
    check = LinksCheck()
    seg = _segment(0, "Jump to section.", links=[_int_link("sec9", "see")])
    tgt = _doc([seg], bookmarks={"sec1"})
    src = _doc([_segment(0)])
    findings = check.run(src, tgt, [], _cfg())

    assert len(findings) >= 1
    assert all(f.category == Category.LINKS for f in findings)
    assert all(f.severity == Severity.HIGH for f in findings)
    assert any("sec9" in f.message for f in findings)


def test_internal_link_with_valid_bookmark_no_finding():
    """Internal link targeting 'sec1' when bookmarks has 'sec1' → no finding."""
    check = LinksCheck()
    seg = _segment(0, "Jump to section.", links=[_int_link("sec1", "see")])
    tgt = _doc([seg], bookmarks={"sec1"})
    src = _doc([_segment(0)])
    findings = check.run(src, tgt, [], _cfg())

    broken = [f for f in findings if "not defined" in f.message]
    assert broken == []


def test_broken_internal_link_snippet_is_display_text():
    """The snippet should be the link display text."""
    check = LinksCheck()
    seg = _segment(0, "See here.", links=[_int_link("missing_anchor", "here")])
    tgt = _doc([seg], bookmarks=set())
    src = _doc([_segment(0)])
    findings = check.run(src, tgt, [], _cfg())

    broken = [f for f in findings if "not defined" in f.message]
    assert len(broken) >= 1
    assert broken[0].snippet == "here"


def test_broken_link_segment_index():
    """Broken internal link finding should carry the correct segment index."""
    check = LinksCheck()
    seg = _segment(5, "See note.", links=[_int_link("nowhere", "note")])
    tgt = _doc([seg], bookmarks=set())
    src = _doc([_segment(5)])
    findings = check.run(src, tgt, [], _cfg())

    broken = [f for f in findings if "not defined" in f.message]
    assert len(broken) >= 1
    assert broken[0].segment_index == 5


# ---------------------------------------------------------------------------
# Link count mismatch (dropped/added)
# ---------------------------------------------------------------------------

def test_dropped_link_flagged():
    """Source has one link, target has none → finding."""
    check = LinksCheck()
    src_seg = _segment(0, "Visit https://a.com", links=[_ext_link("https://a.com")])
    tgt_seg = _segment(0, "访问链接")
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg])
    tgt = _doc([tgt_seg])
    findings = check.run(src, tgt, [pair], _cfg())

    count_findings = [f for f in findings if "count mismatch" in f.message.lower() or "link count" in f.message.lower()]
    assert len(count_findings) >= 1
    assert all(f.severity == Severity.HIGH for f in count_findings)


def test_added_link_in_target_flagged():
    """Source has no links, target has one → finding (added link)."""
    check = LinksCheck()
    src_seg = _segment(0, "Some text")
    tgt_seg = _segment(0, "一些文字", links=[_ext_link("https://extra.com")])
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg])
    tgt = _doc([tgt_seg])
    findings = check.run(src, tgt, [pair], _cfg())

    count_findings = [f for f in findings if "count" in f.message.lower()]
    assert len(count_findings) >= 1


def test_equal_link_counts_no_count_finding():
    """Source and target each have one link → no count mismatch finding."""
    check = LinksCheck()
    src_seg = _segment(0, "Visit https://a.com", links=[_ext_link("https://a.com")])
    tgt_seg = _segment(0, "访问 https://a.com", links=[_ext_link("https://a.com")])
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg])
    tgt = _doc([tgt_seg])
    findings = check.run(src, tgt, [pair], _cfg())

    count_findings = [f for f in findings if "count" in f.message.lower()]
    assert count_findings == []


# ---------------------------------------------------------------------------
# Altered URL (external URL in source missing from target)
# ---------------------------------------------------------------------------

def test_altered_url_flagged():
    """Source has 'https://a.com', target has 'https://b.com' → finding for missing URL."""
    check = LinksCheck()
    src_seg = _segment(0, "a.com", links=[_ext_link("https://a.com")])
    tgt_seg = _segment(0, "b.com", links=[_ext_link("https://b.com")])
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg])
    tgt = _doc([tgt_seg])
    findings = check.run(src, tgt, [pair], _cfg())

    url_findings = [f for f in findings if "https://a.com" in f.message or "https://a.com" in f.snippet]
    assert len(url_findings) >= 1
    assert all(f.severity == Severity.HIGH for f in url_findings)


def test_same_external_url_no_url_finding():
    """Source and target have the same external URL → no altered-URL finding."""
    check = LinksCheck()
    src_seg = _segment(0, "a.com", links=[_ext_link("https://a.com")])
    tgt_seg = _segment(0, "a.com", links=[_ext_link("https://a.com")])
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg])
    tgt = _doc([tgt_seg])
    findings = check.run(src, tgt, [pair], _cfg())

    url_findings = [f for f in findings if "missing from the target" in f.message]
    assert url_findings == []


# ---------------------------------------------------------------------------
# Clean case: valid internal link + equal counts → no findings
# ---------------------------------------------------------------------------

def test_clean_case_no_findings():
    """Internal link to existing bookmark, equal link counts → no findings."""
    check = LinksCheck()
    src_seg = _segment(0, "See intro.", links=[_int_link("intro")])
    tgt_seg = _segment(0, "参见介绍。", links=[_int_link("intro")])
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg], bookmarks={"intro"})
    tgt = _doc([tgt_seg], bookmarks={"intro"})
    findings = check.run(src, tgt, [pair], _cfg())
    assert findings == []


def test_no_links_anywhere_no_findings():
    """Neither source nor target has any links → no findings."""
    check = LinksCheck()
    src_seg = _segment(0, "Plain text.")
    tgt_seg = _segment(0, "纯文字。")
    pair = SegmentPair(source=src_seg, target=tgt_seg)
    src = _doc([src_seg])
    tgt = _doc([tgt_seg])
    findings = check.run(src, tgt, [pair], _cfg())
    assert findings == []
