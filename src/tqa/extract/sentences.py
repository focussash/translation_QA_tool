"""tqa.extract.sentences — Sentence splitting for English and Chinese text.

Pure, side-effect-free. No imports from other tqa subpackages.
Dependencies: stdlib only.

Design notes:
  * split_sentences_en: splits on '. ', '? ', '! ' (terminal punctuation
    followed by whitespace or end-of-string). The terminal punctuation mark
    is NOT included in the returned sentence — keeps sentences clean and
    comparable. Non-empty, stripped results only.

  * split_sentences_zh: splits on '。', '？', '！'. The terminal CJK
    punctuation mark is NOT included in the returned sentence. Non-empty,
    stripped results only.
"""
from __future__ import annotations

import re

# English sentence terminals: . ? !
# Split after the terminal mark when followed by whitespace or end-of-string.
# We keep the mark OUT of the returned text for clean comparison.
_EN_SPLIT_RE = re.compile(r"[.?!]+")

# Chinese sentence terminals
_ZH_SPLIT_RE = re.compile(r"[。？！]+")


def split_sentences_en(text: str) -> list[str]:
    """Split English text into sentences on '.', '?', or '!'.

    Terminal punctuation is consumed and not included in the output.
    Empty and whitespace-only segments are discarded.
    Remaining segments are stripped of leading/trailing whitespace.

    Args:
        text: Input English text.

    Returns:
        List of sentence strings (non-empty, stripped).
    """
    if not text:
        return []
    parts = _EN_SPLIT_RE.split(text)
    return [p.strip() for p in parts if p.strip()]


def split_sentences_zh(text: str) -> list[str]:
    """Split Chinese text into sentences on '。', '？', or '！'.

    Terminal punctuation is consumed and not included in the output.
    Empty and whitespace-only segments are discarded.
    Remaining segments are stripped of leading/trailing whitespace.

    Args:
        text: Input Chinese text.

    Returns:
        List of sentence strings (non-empty, stripped).
    """
    if not text:
        return []
    parts = _ZH_SPLIT_RE.split(text)
    return [p.strip() for p in parts if p.strip()]
