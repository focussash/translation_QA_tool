"""tqa.align.aligner — paragraph alignment between source and target docs.

Three modes of operation:

* **Equal counts** — straight 1:1 pairing with full confidence.
* **strict** — counts differ: emit a single HIGH alignment finding and no pairs.
* **fuzzy** — counts differ: a best-guess, order-preserving anchor-based
  alignment, plus one informational LOW finding describing the matches.

This module is intentionally self-contained: it does NOT import
``tqa.extract``. Anchor extraction is a small local regex helper.
"""
from __future__ import annotations

import re

from tqa.config import Config
from tqa.models import (
    Category,
    Document,
    Finding,
    Segment,
    SegmentPair,
    Severity,
)
from tqa.align.normalize import normalize

# Confidence assigned to pairs matched by a shared anchor vs. by position only.
_ANCHOR_CONFIDENCE = 0.9
_POSITION_CONFIDENCE = 0.5

# Anchor tokens: runs of digits, or ALL-CAPS tokens of length >= 2.
_ANCHOR_RE = re.compile(r"\d+|[A-Z]{2,}")


def _anchors(text: str) -> set[str]:
    """Extract anchor tokens (digit runs and ALL-CAPS tokens) from *text*."""
    return set(_ANCHOR_RE.findall(text))


def _shares_anchor(a: Segment, b: Segment) -> bool:
    """True when two segments share at least one anchor token."""
    return bool(_anchors(a.text) & _anchors(b.text))


def align(
    src: Document, tgt: Document, cfg: Config
) -> tuple[list[SegmentPair], list[Finding]]:
    """Align *src* and *tgt* paragraphs, returning pairs and findings."""
    src = normalize(src, cfg)
    tgt = normalize(tgt, cfg)

    s_segs = src.segments
    t_segs = tgt.segments

    # --- Equal counts: trivial 1:1 alignment -----------------------------
    if len(s_segs) == len(t_segs):
        pairs = [
            SegmentPair(source=s, target=t, confidence=1.0, heuristic=False)
            for s, t in zip(s_segs, t_segs)
        ]
        return pairs, []

    # --- strict mode: refuse to guess ------------------------------------
    if cfg.alignment_mode == "strict":
        divergence = _first_divergence(s_segs, t_segs)
        finding = Finding(
            category=Category.ALIGNMENT,
            severity=Severity.HIGH,
            segment_index=divergence,
            message=(
                f"Paragraph counts differ: src={len(s_segs)} tgt={len(t_segs)}; "
                "alignment-dependent checks skipped"
            ),
        )
        return [], [finding]

    # --- fuzzy mode: best-guess anchor-based alignment -------------------
    return _fuzzy_align(s_segs, t_segs)


def _first_divergence(s_segs: list[Segment], t_segs: list[Segment]) -> int:
    """Index of the first position where the two segment lists diverge.

    With unequal counts this is simply the length of the shorter list (the
    first index that exists in one but not the other).
    """
    return min(len(s_segs), len(t_segs))


def _fuzzy_align(
    s_segs: list[Segment], t_segs: list[Segment]
) -> tuple[list[SegmentPair], list[Finding]]:
    """Order-preserving anchor-based alignment with positional fallback.

    Two deterministic passes:

    1. **Anchor pass** — walk sources and, monotonically (never going
       backwards in the target), claim the first not-yet-used target that
       shares an anchor. This guarantees anchored sources reach their
       anchored targets even when intervening sources have no anchors.
    2. **Position pass** — assign each remaining unmatched source to a
       remaining unmatched target, preserving order, by relative position.
    """
    n_s = len(s_segs)
    n_t = len(t_segs)

    # Pass 1: monotonic anchor matching.
    s_to_t: dict[int, int] = {}        # source list-pos -> target list-pos
    confidences: dict[int, float] = {}  # source list-pos -> confidence
    next_tj = 0
    for si in range(n_s):
        for tj in range(next_tj, n_t):
            if _shares_anchor(s_segs[si], t_segs[tj]):
                s_to_t[si] = tj
                confidences[si] = _ANCHOR_CONFIDENCE
                next_tj = tj + 1
                break

    # Pass 2: positional fallback for the leftovers (order-preserving).
    used_t = set(s_to_t.values())
    free_s = [si for si in range(n_s) if si not in s_to_t]
    free_t = [tj for tj in range(n_t) if tj not in used_t]
    for si, tj in zip(free_s, free_t):
        s_to_t[si] = tj
        confidences[si] = _POSITION_CONFIDENCE

    # Emit pairs in source order.
    pairs: list[SegmentPair] = []
    matched: list[tuple[int, int]] = []
    for si in sorted(s_to_t):
        tj = s_to_t[si]
        s = s_segs[si]
        t = t_segs[tj]
        pairs.append(
            SegmentPair(
                source=s,
                target=t,
                confidence=confidences[si],
                heuristic=True,
            )
        )
        matched.append((s.index, t.index))

    matched_str = ", ".join(f"({a}, {b})" for a, b in matched)
    finding = Finding(
        category=Category.ALIGNMENT,
        severity=Severity.LOW,
        segment_index=0,
        message=(
            f"Heuristic (fuzzy) alignment applied; paragraph counts differ "
            f"(src={n_s} tgt={n_t}). Matched (src_index, tgt_index) pairs: "
            f"{matched_str}"
        ),
    )
    return pairs, [finding]
