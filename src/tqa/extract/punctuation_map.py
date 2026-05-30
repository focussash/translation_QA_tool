"""tqa.extract.punctuation_map -- EN<->ZH punctuation mappings and validators.

Pure, side-effect-free. No imports from other tqa subpackages.
Dependencies: stdlib only.

NOTE: All non-ASCII characters use explicit unicode escape sequences so this
file is safe to read/write regardless of the process encoding (cp1252 etc.).
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# EN_TO_ZH mapping (spec-mandated keys and values)
# All ZH characters expressed as \uXXXX or \UXXXXXXXX escapes.
# ---------------------------------------------------------------------------

EN_TO_ZH: dict[str, str] = {
    ".":   "。",          # IDEOGRAPHIC FULL STOP
    ",":   "，",          # FULLWIDTH COMMA
    ";":   "；",          # FULLWIDTH SEMICOLON
    ":":   "：",          # FULLWIDTH COLON
    "?":   "？",          # FULLWIDTH QUESTION MARK
    "!":   "！",          # FULLWIDTH EXCLAMATION MARK
    "(":   "（",          # FULLWIDTH LEFT PARENTHESIS
    ")":   "）",          # FULLWIDTH RIGHT PARENTHESIS
    '"':   "“",          # LEFT DOUBLE QUOTATION MARK
    "—": "——", # EM DASH -> double EM DASH
    "...": "……",    # HORIZONTAL ELLIPSIS x2 (Chinese convention)
}

# ---------------------------------------------------------------------------
# CJK Unicode range helper
# ---------------------------------------------------------------------------

# Code point ranges for CJK characters (no non-ASCII literals in source).
_CJK_RANGES: tuple[tuple[int, int], ...] = (
    (0x4E00,  0x9FFF),   # CJK Unified Ideographs
    (0x3400,  0x4DBF),   # CJK Extension A
    (0x20000, 0x2A6DF),  # CJK Extension B
    (0x2A700, 0x2B73F),  # CJK Extension C
    (0x2B740, 0x2B81F),  # CJK Extension D
    (0xF900,  0xFAFF),   # CJK Compatibility Ideographs
    (0x2F800, 0x2FA1F),  # CJK Compatibility Supplement
    (0x3000,  0x303F),   # CJK Symbols and Punctuation
    (0xFF00,  0xFFEF),   # Halfwidth and Fullwidth Forms
)


def _is_cjk(ch: str) -> bool:
    """Return True if *ch* is a CJK character (Unicode code-point comparison)."""
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _CJK_RANGES)


# ---------------------------------------------------------------------------
# is_fullwidth_expected_violation
# ---------------------------------------------------------------------------

# Half-width ASCII punctuation that has a full-width ZH equivalent
# and should not appear between CJK characters.
_HALFWIDTH_PUNCTS: frozenset[str] = frozenset(".,;:?!")


def is_fullwidth_expected_violation(zh_text: str) -> list[str]:
    """Find half-width punctuation appearing between CJK characters.

    When a half-width ASCII punctuation mark (one of . , ; : ? !)
    appears sandwiched between two CJK characters, it is flagged as a
    violation -- full-width equivalents are expected in that context.

    Args:
        zh_text: Chinese text to inspect.

    Returns:
        List of offending half-width punctuation marks (deduplicated,
        in order of first appearance).
    """
    violations: list[str] = []
    seen: set[str] = set()
    chars = list(zh_text)

    for i, ch in enumerate(chars):
        if ch not in _HALFWIDTH_PUNCTS:
            continue
        # Find nearest non-space neighbours
        prev_idx = i - 1
        while prev_idx >= 0 and chars[prev_idx] == " ":
            prev_idx -= 1
        next_idx = i + 1
        while next_idx < len(chars) and chars[next_idx] == " ":
            next_idx += 1

        prev_is_cjk = prev_idx >= 0 and _is_cjk(chars[prev_idx])
        next_is_cjk = next_idx < len(chars) and _is_cjk(chars[next_idx])

        if prev_is_cjk and next_is_cjk:
            if ch not in seen:
                violations.append(ch)
                seen.add(ch)

    return violations


# ---------------------------------------------------------------------------
# paired_balance_errors
# ---------------------------------------------------------------------------

# Pairs to check: (open, close) -- all as unicode escapes for safety.
_PAIRS: list[tuple[str, str]] = [
    ("(", ")"),           # ASCII parentheses
    ("[", "]"),           # ASCII square brackets
    ("（", "）"), # FULLWIDTH PARENTHESES
    ("「", "」"), # CORNER BRACKETS
    ("“", "”"), # DOUBLE QUOTATION MARKS
    ("《", "》"), # DOUBLE ANGLE BRACKETS (book title marks)
]

# Derived lookups
_CLOSE_TO_OPEN: dict[str, str] = {close: open_ for open_, close in _PAIRS}
_OPEN_CHARS: frozenset[str] = frozenset(open_ for open_, _ in _PAIRS)
_CLOSE_CHARS: frozenset[str] = frozenset(close for _, close in _PAIRS)


def paired_balance_errors(text: str) -> list[str]:
    """Check for unbalanced bracket/quote pairs in *text*.

    Pairs checked: () [] and their fullwidth/CJK equivalents.

    Uses a stack-based algorithm. Each imbalance (unmatched open or
    unexpected close) generates one description string.

    Args:
        text: Text to check.

    Returns:
        List of description strings, one per imbalance. Empty list if
        all pairs are balanced.
    """
    if not text:
        return []

    stack: list[tuple[str, int]] = []   # (open_char, position)
    errors: list[str] = []

    for i, ch in enumerate(text):
        if ch in _OPEN_CHARS:
            stack.append((ch, i))
        elif ch in _CLOSE_CHARS:
            expected_open = _CLOSE_TO_OPEN[ch]
            if stack and stack[-1][0] == expected_open:
                stack.pop()
            else:
                errors.append(
                    "Unexpected closing '{}' at position {}".format(ch, i)
                )

    for open_ch, pos in stack:
        errors.append(
            "Unmatched opening '{}' at position {}".format(open_ch, pos)
        )

    return errors
