"""tqa.extract.dates_extract — Extract date values from text.

Pure, side-effect-free. No imports from other tqa subpackages.
Dependencies: stdlib + python-dateutil.

Handles:
  * English dates parsed by dateutil (e.g. "January 5, 2020")
  * ISO dates (e.g. "2020-01-05") — also handled by dateutil
  * Chinese dates via explicit regex (e.g. "2020年1月5日")
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from dateutil import parser as _du_parser
from dateutil.parser import ParserError

# Fixed default used for dateutil so results are deterministic regardless of
# the current date.  Day=1 is chosen so that any "leftover" day from a
# month-year-only input stays at 1 — we detect and remove it below.
_DATEUTIL_DEFAULT = datetime(1900, 1, 1)


@dataclass(frozen=True)
class DateValue:
    year: int | None
    month: int | None
    day: int | None


# ---------------------------------------------------------------------------
# Chinese date patterns
# ---------------------------------------------------------------------------

# Full: 2020年1月5日  — year + month + day
_ZH_FULL_RE = re.compile(
    r"(?P<year>\d{4})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日"
)

# Year only: 2020年 (no month/day)
_ZH_YEAR_RE = re.compile(
    r"(?P<year>\d{4})年(?!\d)"
)

# Year + month: 2020年1月 (no day)
_ZH_YM_RE = re.compile(
    r"(?P<year>\d{4})年(?P<month>\d{1,2})月(?![\d日])"
)


def _extract_zh_dates(text: str) -> list[tuple[DateValue, int, int]]:
    """Extract Chinese dates, returning (DateValue, start, end) tuples."""
    results: list[tuple[DateValue, int, int]] = []

    # Most specific first: full date (year+month+day)
    for m in _ZH_FULL_RE.finditer(text):
        dv = DateValue(
            year=int(m.group("year")),
            month=int(m.group("month")),
            day=int(m.group("day")),
        )
        results.append((dv, m.start(), m.end()))

    # Year+month (no day) — only if not already covered
    for m in _ZH_YM_RE.finditer(text):
        if any(m.start() >= s and m.end() <= e for _, s, e in results):
            continue
        dv = DateValue(
            year=int(m.group("year")),
            month=int(m.group("month")),
            day=None,
        )
        results.append((dv, m.start(), m.end()))

    # Year only — only if not already covered
    for m in _ZH_YEAR_RE.finditer(text):
        if any(m.start() >= s and m.end() <= e for _, s, e in results):
            continue
        dv = DateValue(
            year=int(m.group("year")),
            month=None,
            day=None,
        )
        results.append((dv, m.start(), m.end()))

    return results


# ---------------------------------------------------------------------------
# English / ISO dates via dateutil
# ---------------------------------------------------------------------------

# Patterns that dateutil can parse: ISO YYYY-MM-DD, written English dates
# We use a heuristic scan: look for plausible date substrings.

# ISO date: YYYY-MM-DD
_ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")

# Written English month names (abbreviated or full)
_MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
    "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep",
    "Oct", "Nov", "Dec",
)
_MONTH_PAT = "|".join(_MONTH_NAMES)

# Pattern: "Month D, YYYY" or "D Month YYYY" or "Month YYYY"
_EN_DATE_RE = re.compile(
    r"\b(?:" + _MONTH_PAT + r")\b[^.!?;]{0,20}?\b\d{4}\b",
    re.IGNORECASE,
)

# Detects an explicit day number (1–31) inside a matched date string, before
# the 4-digit year.  Used to decide whether `day` is present or fabricated.
_DAY_IN_MATCH_RE = re.compile(
    r"\b([1-9]|[12]\d|3[01])\b(?=.*\b\d{4}\b)",
    re.IGNORECASE,
)


def _extract_en_dates(text: str) -> list[tuple[DateValue, int, int]]:
    """Extract ISO and English dates using dateutil."""
    results: list[tuple[DateValue, int, int]] = []

    # ISO dates first
    for m in _ISO_RE.finditer(text):
        try:
            dt = _du_parser.parse(m.group())
            dv = DateValue(year=dt.year, month=dt.month, day=dt.day)
            results.append((dv, m.start(), m.end()))
        except (ParserError, ValueError, OverflowError):
            pass

    # English written dates
    for m in _EN_DATE_RE.finditer(text):
        # Check no overlap with already-found spans
        if any(m.start() < e and m.end() > s for _, s, e in results):
            continue
        try:
            matched = m.group()
            dt = _du_parser.parse(matched, default=_DATEUTIL_DEFAULT)
            has_day = bool(_DAY_IN_MATCH_RE.search(matched))
            dv = DateValue(
                year=dt.year,
                month=dt.month,
                day=dt.day if has_day else None,
            )
            results.append((dv, m.start(), m.end()))
        except (ParserError, ValueError, OverflowError, TypeError):
            pass

    return results


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_dates(text: str) -> list[DateValue]:
    """Extract all date values from *text*, returning DateValue objects.

    Handles English dates (via dateutil), ISO dates, and Chinese 年月日 dates.
    Returns dates in order of appearance.
    """
    if not text:
        return []

    zh_hits = _extract_zh_dates(text)
    en_hits = _extract_en_dates(text)

    # Merge, deduplicate overlapping spans (ZH takes priority for ZH text)
    all_hits: list[tuple[DateValue, int, int]] = []
    used_spans: list[tuple[int, int]] = []

    def overlaps(s: int, e: int) -> bool:
        return any(s < ue and e > us for us, ue in used_spans)

    # ZH first
    for dv, start, end in zh_hits:
        if not overlaps(start, end):
            all_hits.append((dv, start, end))
            used_spans.append((start, end))

    # Then EN/ISO
    for dv, start, end in en_hits:
        if not overlaps(start, end):
            all_hits.append((dv, start, end))
            used_spans.append((start, end))

    # Sort by position in text
    all_hits.sort(key=lambda x: x[1])
    return [dv for dv, _, _ in all_hits]
