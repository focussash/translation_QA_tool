"""tqa.extract.tokens — Extract preserved (ALL-CAPS) tokens from text.

Pure, side-effect-free. No imports from other tqa subpackages.
Dependencies: stdlib only.
"""
from __future__ import annotations

import re

# Matches ALL-CAPS words optionally followed by alphanumeric chars (e.g. ISO9001)
# A token qualifies if every *letter* in it is uppercase (digits are neutral).
_TOKEN_RE = re.compile(r"\b([A-Z][A-Z0-9]*)\b")


def extract_preserved(
    text: str,
    min_len: int,
    whitelist: frozenset[str],
) -> list[str]:
    """Return ALL-CAPS tokens of length >= min_len not in *whitelist*.

    A token qualifies when:
      * It consists only of uppercase ASCII letters and digits (no lowercase).
      * It has at least one uppercase letter.
      * Its total length >= min_len.
      * It is NOT in the whitelist.

    Tokens are returned in order of first appearance. Duplicates are kept.

    Args:
        text:      Input string to scan.
        min_len:   Minimum token length (inclusive).
        whitelist: Set of tokens to exclude (case-sensitive).

    Returns:
        List of qualifying token strings in order of appearance.
    """
    results: list[str] = []
    for m in _TOKEN_RE.finditer(text):
        token = m.group(1)
        if len(token) < min_len:
            continue
        if token in whitelist:
            continue
        results.append(token)
    return results
