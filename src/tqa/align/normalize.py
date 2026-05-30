"""tqa.align.normalize — document normalization prior to alignment.

Drops empty / whitespace-only segments and reassigns ``Segment.index`` to a
contiguous 0..n-1 range, returning a brand new :class:`Document` without
mutating the input.
"""
from __future__ import annotations

from dataclasses import replace

from tqa.config import Config
from tqa.models import Document, Segment


def normalize(doc: Document, cfg: Config) -> Document:
    """Return a new ``Document`` with blank segments dropped and reindexed.

    Empty or whitespace-only segments are removed. Remaining segments keep
    their runs and links and receive new contiguous indices (0..n-1) in order.
    The input document and its segments are not mutated.
    """
    kept: list[Segment] = []
    for seg in doc.segments:
        if seg.text.strip() == "":
            continue
        kept.append(replace(seg, index=len(kept)))

    return replace(doc, segments=kept)
