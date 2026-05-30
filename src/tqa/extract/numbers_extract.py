"""tqa.extract.numbers_extract — Extract numeric tokens from text.

Pure, side-effect-free. No imports from other tqa subpackages.
Dependencies: stdlib + cn2an.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import cn2an


@dataclass(frozen=True)
class NumToken:
    value: float          # normalized numeric value (magnitude; sign separate)
    sign: int             # -1 if negative, 0 otherwise
    is_plus_minus: bool   # True if preceded by '±'
    raw: str


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

# Regex pieces
_SCI = r"\d+(?:\.\d+)?[eE][+-]?\d+"          # 1.2e3, 1E-4
_FLOAT = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\d+"  # 1,000 | 3.14 | 42

# Full number pattern (matches scientific first, then float/int)
_NUM_PAT = re.compile(
    r"(?P<pm>[±])?(?P<neg>[-−])?(?P<num>" + _SCI + r"|" + _FLOAT + r")(?P<pct>%)?",
)

# Chinese numeral characters — detect if text might contain them
_CJK_NUM_RE = re.compile(
    r"[零一二三四五六七八九十百千万亿兆]+",
)


def _parse_num_str(raw_num: str) -> float:
    """Parse a raw numeric string (may contain commas) to float."""
    cleaned = raw_num.replace(",", "")
    return float(cleaned)


def _try_cn2an(text: str) -> list[tuple[str, float, int, int]]:
    """
    Find Chinese numeral substrings and return (raw, value, start, end) tuples.
    Uses cn2an to convert; skips if conversion fails.
    """
    results = []
    for m in _CJK_NUM_RE.finditer(text):
        raw = m.group()
        try:
            val = float(cn2an.cn2an(raw, mode="smart"))
            results.append((raw, val, m.start(), m.end()))
        except Exception:
            pass
    return results


def _positions_overlap(start1: int, end1: int, start2: int, end2: int) -> bool:
    return start1 < end2 and start2 < end1


# Range separators: en-dash, em-dash, hyphen between numbers
_RANGE_RE = re.compile(
    r"(?P<a>" + _SCI + r"|" + _FLOAT + r")"
    r"(?P<sep>[–—-])"
    r"(?P<b>" + _SCI + r"|" + _FLOAT + r")"
    r"(?P<pct>%)?",
)


def extract_numbers(text: str) -> list[NumToken]:
    """Extract all numeric tokens from *text*, handling:

    * Thousands separators (1,000)
    * Decimals (3.14)
    * Percentages (12.5%)
    * Negatives (-3 → value=3.0, sign=-1)
    * Plus-minus (±2 → is_plus_minus=True)
    * Ranges (3–5, 3-5 → two tokens)
    * Scientific notation (1.2e3 → 1200.0)
    * Chinese numerals via cn2an (三千 → 3000.0)
    """
    if not text:
        return []

    tokens: list[NumToken] = []
    # Track character spans already consumed so we don't double-count
    used_spans: list[tuple[int, int]] = []

    # --- Pass 1: ranges (must be detected before plain numbers to avoid
    # consuming the hyphen as a negative sign)
    for m in _RANGE_RE.finditer(text):
        start, end = m.start(), m.end()
        # Check no overlap with already-used spans
        if any(_positions_overlap(start, end, s, e) for s, e in used_spans):
            continue
        used_spans.append((start, end))
        raw_a = m.group("a")
        raw_b = m.group("b")
        val_a = _parse_num_str(raw_a)
        val_b = _parse_num_str(raw_b)
        tokens.append(NumToken(value=val_a, sign=0, is_plus_minus=False, raw=raw_a))
        tokens.append(NumToken(value=val_b, sign=0, is_plus_minus=False, raw=raw_b))

    # --- Pass 2: Chinese numerals
    for raw, val, start, end in _try_cn2an(text):
        if any(_positions_overlap(start, end, s, e) for s, e in used_spans):
            continue
        used_spans.append((start, end))
        tokens.append(NumToken(value=val, sign=0, is_plus_minus=False, raw=raw))

    # --- Pass 3: regular numeric tokens (with optional ± or - prefix)
    # We need to be careful: a leading '-' for a range was already consumed.
    # Walk through matches and skip spans already used.
    for m in _NUM_PAT.finditer(text):
        start, end = m.start(), m.end()
        num_str = m.group("num")
        if not num_str:
            continue
        # Determine span of the number token (include ± and - prefix chars)
        if any(_positions_overlap(start, end, s, e) for s, e in used_spans):
            continue
        used_spans.append((start, end))

        is_pm = bool(m.group("pm"))
        is_neg = bool(m.group("neg"))
        sign = -1 if (is_neg and not is_pm) else 0
        value = _parse_num_str(num_str)
        tokens.append(NumToken(
            value=value,
            sign=sign,
            is_plus_minus=is_pm,
            raw=m.group(0),
        ))

    # Sort tokens by their order of appearance in the text
    # We do this by re-scanning to find positions of each token's raw string
    # but a simpler approach: re-collect in order using a fresh scan.
    # The multi-pass approach above doesn't guarantee order, so we re-sort
    # by start position. We stored spans in used_spans as we found them
    # per pass (not necessarily text order). Re-sort by rebuilding.
    #
    # Rebuild in text order by associating each token with its start position:
    return _sort_tokens_in_text_order(text, tokens, used_spans)


def _sort_tokens_in_text_order(
    text: str, tokens: list[NumToken], used_spans: list[tuple[int, int]]
) -> list[NumToken]:
    """Return tokens sorted by their first occurrence position in text."""
    assigned_spans: set[tuple[int, int]] = set()

    def find_span_for_token(tok: NumToken) -> int:
        """Find first unassigned position of tok.raw in text."""
        raw = tok.raw
        start = 0
        while True:
            idx = text.find(raw, start)
            if idx == -1:
                return -1
            span = (idx, idx + len(raw))
            if span not in assigned_spans:
                assigned_spans.add(span)
                return idx
            start = idx + 1

    positioned = [(find_span_for_token(tok), tok) for tok in tokens]
    positioned.sort(key=lambda x: x[0])
    return [tok for _, tok in positioned if _ >= 0]
