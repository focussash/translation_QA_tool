"""tqa.checks.formatting — FormattingCheck: verify run-level formatting parity.

Structurally conforms to tqa.checks.base.SegmentCheck (Protocol).
Do NOT subclass SegmentCheck; just match its structural shape.

Because EN and ZH text cannot be aligned character-by-character, this check
uses two strategies:

* **loose** (always applied as a baseline): compare the SET of formats present
  on each side and flag any format present on one side but not the other.
* **medium / strict**: additionally pinpoint mismatches using shared "anchor"
  tokens (numbers and preserved ALL-CAPS tokens that appear verbatim on both
  sides). An anchored finding is more specific, so when an anchor pinpoints a
  given format the corresponding paragraph-level finding is suppressed to
  avoid duplicate noise.
"""
from __future__ import annotations

from tqa.config import Config
from tqa.extract.numbers_extract import extract_numbers
from tqa.extract.tokens import extract_preserved
from tqa.models import Category, Finding, RunFmt, Segment, SegmentPair, Severity

# The five formatting flags, in a stable order for deterministic output.
_FORMATS: tuple[str, ...] = (
    "bold",
    "italic",
    "underline",
    "superscript",
    "subscript",
)


def _run_spans(segment: Segment) -> list[tuple[int, int, RunFmt]]:
    """Return ``[start, end)`` char offsets in ``segment.text`` per run."""
    spans: list[tuple[int, int, RunFmt]] = []
    offset = 0
    for run in segment.runs:
        end = offset + len(run.text)
        spans.append((offset, end, run.fmt))
        offset = end
    return spans


def _present_formats(segment: Segment) -> set[str]:
    """Return the set of formats with at least one run flagged True."""
    present: set[str] = set()
    for run in segment.runs:
        for fmt in _FORMATS:
            if getattr(run.fmt, fmt):
                present.add(fmt)
    return present


def _fmt_at(segment: Segment, start: int, end: int) -> set[str]:
    """Return formats True on ANY run overlapping ``[start, end)``.

    Anchors may span multiple runs; we treat "any covering run has the flag"
    as the format being present for the anchor, so dropping the flag on only
    part of a multi-run anchor still counts as a mismatch.
    """
    present: set[str] = set()
    for r_start, r_end, fmt in _run_spans(segment):
        if r_start < end and start < r_end:  # overlap
            for name in _FORMATS:
                if getattr(fmt, name):
                    present.add(name)
    return present


def _anchor_candidates(segment: Segment, cfg: Config) -> list[str]:
    """Anchor token strings for a segment: numbers + preserved tokens."""
    text = segment.text
    candidates = [t.raw for t in extract_numbers(text)]
    candidates += extract_preserved(
        text, cfg.preserved_min_len, cfg.preserved_whitelist
    )
    return candidates


class FormattingCheck:
    """Check that run-level formatting is preserved across a segment pair."""

    name: str = "formatting"
    category: Category = Category.FORMATTING

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        strictness = cfg.checks["formatting"].strictness
        idx = pair.target.index
        findings: list[Finding] = []

        # Formats already pinpointed by an anchor — suppress the matching
        # paragraph-level finding to limit duplicate noise.
        anchored_formats: set[str] = set()

        # --- Anchor-based pinpointing (medium / strict only) ---------------
        # NOTE: "strict" currently behaves identically to "medium" — it is
        # reserved for future, more aggressive checks (e.g. run-boundary checks
        # or whitespace-sensitive comparisons) and has no distinct behaviour yet.
        if strictness in ("medium", "strict"):
            src_anchors = _anchor_candidates(pair.source, cfg)
            tgt_text = pair.target.text
            seen: set[str] = set()

            for anchor in src_anchors:
                if not anchor or anchor in seen:
                    continue
                seen.add(anchor)

                # Collect ALL non-overlapping occurrences of this anchor in
                # source and target, left to right.
                def _all_occurrences(text: str, token: str) -> list[int]:
                    positions: list[int] = []
                    start = 0
                    while True:
                        pos = text.find(token, start)
                        if pos == -1:
                            break
                        positions.append(pos)
                        start = pos + len(token)
                    return positions

                src_positions = _all_occurrences(pair.source.text, anchor)
                tgt_positions = _all_occurrences(tgt_text, anchor)

                # Anchor must appear on both sides to be usable.
                if not src_positions or not tgt_positions:
                    continue

                # Compare the i-th source occurrence with the i-th target
                # occurrence for i in range(min(count_src, count_tgt)).
                # If one side has more occurrences than the other, the excess
                # occurrences are left uncompared (no finding emitted for them).
                alen = len(anchor)
                for s_idx, t_idx in zip(src_positions, tgt_positions):
                    src_fmts = _fmt_at(pair.source, s_idx, s_idx + alen)
                    tgt_fmts = _fmt_at(pair.target, t_idx, t_idx + alen)
                    for fmt in _FORMATS:
                        in_src = fmt in src_fmts
                        in_tgt = fmt in tgt_fmts
                        if in_src == in_tgt:
                            continue
                        anchored_formats.add(fmt)
                        direction = (
                            "present in source but absent in target"
                            if in_src
                            else "present in target but absent in source"
                        )
                        findings.append(Finding(
                            category=Category.FORMATTING,
                            severity=Severity.MEDIUM,
                            segment_index=idx,
                            message=(
                                f"Formatting '{fmt}' on '{anchor}' is {direction}."
                            ),
                            source_text=pair.source.text,
                            target_text=tgt_text,
                            snippet=anchor,
                        ))

        # --- Paragraph-level set comparison (loose baseline, always) -------
        src_present = _present_formats(pair.source)
        tgt_present = _present_formats(pair.target)
        for fmt in _FORMATS:
            if fmt in anchored_formats:
                continue  # already reported more specifically
            in_src = fmt in src_present
            in_tgt = fmt in tgt_present
            if in_src == in_tgt:
                continue
            direction = (
                "present in source but absent in target"
                if in_src
                else "present in target but absent in source"
            )
            findings.append(Finding(
                category=Category.FORMATTING,
                severity=Severity.MEDIUM,
                segment_index=idx,
                message=f"Formatting '{fmt}' is {direction}.",
                source_text=pair.source.text,
                target_text=pair.target.text,
                snippet="",
            ))

        return findings
