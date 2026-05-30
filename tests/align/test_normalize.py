"""Tests for tqa.align.normalize."""
from __future__ import annotations

from tqa.align.normalize import normalize
from tqa.config import Config
from tqa.models import Document, Run, Segment


def _doc(texts: list[str]) -> Document:
    return Document(
        segments=[Segment(index=i, runs=[Run(text=t)]) for i, t in enumerate(texts)]
    )


def test_drops_blank_and_reindexes():
    cfg = Config.default()
    doc = _doc(["first", "   ", "second"])

    out = normalize(doc, cfg)

    assert [s.index for s in out.segments] == [0, 1]
    assert [s.text for s in out.segments] == ["first", "second"]


def test_does_not_mutate_input():
    cfg = Config.default()
    doc = _doc(["first", "", "second"])
    original_indices = [s.index for s in doc.segments]
    original_len = len(doc.segments)

    normalize(doc, cfg)

    assert len(doc.segments) == original_len
    assert [s.index for s in doc.segments] == original_indices


def test_preserves_links_of_kept_segments():
    from tqa.models import Link

    cfg = Config.default()
    link = Link(kind="hyperlink", display="x", target="http://e", is_internal=False)
    seg = Segment(index=0, runs=[Run(text="hello")], links=[link])
    blank = Segment(index=1, runs=[Run(text="  ")])
    doc = Document(segments=[blank, seg])

    out = normalize(doc, cfg)

    assert len(out.segments) == 1
    assert out.segments[0].links == [link]
    assert out.segments[0].index == 0
