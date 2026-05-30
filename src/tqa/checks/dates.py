"""tqa.checks.dates — DatesCheck: verify date values are preserved.

Structurally conforms to tqa.checks.base.SegmentCheck (Protocol).
Do NOT subclass SegmentCheck; just match its structural shape.
"""
from __future__ import annotations

from tqa.config import Config
from tqa.extract.dates_extract import DateValue, extract_dates
from tqa.models import Category, Finding, SegmentPair, Severity


class DatesCheck:
    """Check that every date value in the source appears in the target."""

    name: str = "dates"
    category: Category = Category.DATES

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        src_dates = extract_dates(pair.source.text)
        tgt_dates = extract_dates(pair.target.text)

        # Bare year-only DateValues (month=None, day=None) are already covered
        # by NumbersCheck and must NOT be compared here — doing so causes
        # spurious DATES findings for aligned pairs like "2020" ↔ "2020年".
        def _has_month_or_day(dv: DateValue) -> bool:
            return dv.month is not None or dv.day is not None

        src_set = {dv for dv in src_dates if _has_month_or_day(dv)}
        tgt_set = {dv for dv in tgt_dates if _has_month_or_day(dv)}

        findings: list[Finding] = []
        idx = pair.target.index

        # Dates in source not found in target
        for dv in src_set - tgt_set:
            findings.append(Finding(
                category=Category.DATES,
                severity=Severity.HIGH,
                segment_index=idx,
                message=f"Source date {_fmt(dv)} is missing or altered in translation.",
                source_text=_fmt(dv),
                target_text="",
                snippet="",
            ))

        # Dates in target not present in source
        for dv in tgt_set - src_set:
            findings.append(Finding(
                category=Category.DATES,
                severity=Severity.HIGH,
                segment_index=idx,
                message=f"Target date {_fmt(dv)} has no counterpart in source.",
                source_text="",
                target_text=_fmt(dv),
                snippet=_fmt(dv),
            ))

        return findings


def _fmt(dv: DateValue) -> str:
    """Format a DateValue as a human-readable ISO-style string.

    Examples:
        DateValue(2020, 1, 5)       → "2020-01-05"
        DateValue(2020, 3, None)    → "2020-03"
        DateValue(2020, None, None) → "2020"
    """
    if dv.year is None:
        return "unknown"
    if dv.month is None:
        return str(dv.year)
    if dv.day is None:
        return f"{dv.year}-{dv.month:02d}"
    return f"{dv.year}-{dv.month:02d}-{dv.day:02d}"
