"""tqa.checks.punctuation — PunctuationCheck: per-segment punctuation QA.

Implements SegmentCheck (structural, not inherited).
Severity: LOW.  Category: PUNCTUATION.

Strictness levels (read from cfg.checks["punctuation"].strictness):
  loose   – paired-balance errors + half-width-between-CJK violations.
  medium  – above + terminal-punctuation correspondence per sentence.
  strict  – above + per-sentence presence of every mapped EN→ZH mark.
"""
from __future__ import annotations

from tqa.config import Config
from tqa.extract.punctuation_map import (
    EN_TO_ZH,
    is_fullwidth_expected_violation,
    paired_balance_errors,
)
from tqa.extract.sentences import split_sentences_zh
from tqa.models import Category, Finding, SegmentPair, Severity

# Terminal punctuation that should have a CJK equivalent at sentence end.
_EN_TERMINALS: frozenset[str] = frozenset(".?!")
_ZH_TERMINALS: frozenset[str] = frozenset(["。", "？", "！"])


class PunctuationCheck:
    """SegmentCheck for punctuation correctness in ZH translations."""

    name: str = "punctuation"
    category: Category = Category.PUNCTUATION

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        strictness = cfg.checks["punctuation"].strictness
        findings: list[Finding] = []
        idx = pair.target.index

        # ---- LOOSE (always) ----
        findings.extend(self._check_balance(pair.target.text, idx))
        findings.extend(self._check_fullwidth(pair.target.text, idx))

        if strictness not in {"medium", "strict"}:
            return findings

        # ---- MEDIUM ----
        findings.extend(self._check_terminal(pair.source.text, pair.target.text, idx))

        if strictness != "strict":
            return findings

        # ---- STRICT ----
        findings.extend(self._check_mark_presence(pair.source.text, pair.target.text, idx))

        return findings

    # ------------------------------------------------------------------
    # LOOSE helpers
    # ------------------------------------------------------------------

    def _check_balance(self, text: str, idx: int) -> list[Finding]:
        errors = paired_balance_errors(text)
        out: list[Finding] = []
        for err in errors:
            out.append(Finding(
                category=self.category,
                severity=Severity.LOW,
                segment_index=idx,
                message=f"Unbalanced bracket/quote in target: {err}",
                target_text=text,
                snippet=err,
            ))
        return out

    def _check_fullwidth(self, text: str, idx: int) -> list[Finding]:
        violations = is_fullwidth_expected_violation(text)
        out: list[Finding] = []
        for mark in violations:
            out.append(Finding(
                category=self.category,
                severity=Severity.LOW,
                segment_index=idx,
                message=(
                    f"Half-width punctuation '{mark}' found between CJK characters; "
                    f"expected full-width equivalent '{EN_TO_ZH.get(mark, mark)}'"
                ),
                target_text=text,
                snippet=mark,
            ))
        return out

    # ------------------------------------------------------------------
    # MEDIUM helper
    # ------------------------------------------------------------------

    def _check_terminal(self, src_text: str, tgt_text: str, idx: int) -> list[Finding]:
        """For each source sentence ending with a terminal mark, the
        corresponding (by index) target sentence should end with a ZH terminal.
        """
        tgt_sentences = split_sentences_zh(tgt_text)

        # Determine which source sentences originally ended with a terminal.
        # split_sentences_en strips the terminal, so we reconstruct from raw.
        src_raw_sentences = _raw_sentences_en(src_text)
        tgt_raw_sentences = _raw_sentences_zh(tgt_text)
        out: list[Finding] = []

        for i, raw_src in enumerate(src_raw_sentences):
            stripped = raw_src.rstrip()
            if not stripped or stripped[-1] not in _EN_TERMINALS:
                continue
            en_terminal = stripped[-1]
            zh_expected = EN_TO_ZH.get(en_terminal, "")
            if not zh_expected:
                continue
            # Is there a corresponding target sentence?
            if i >= len(tgt_sentences):
                out.append(Finding(
                    category=self.category,
                    severity=Severity.LOW,
                    segment_index=idx,
                    message=(
                        f"Source sentence {i} ends with '{en_terminal}' but "
                        f"no corresponding target sentence found."
                    ),
                    source_text=raw_src.strip(),
                ))
                continue
            # The ZH terminal was stripped from tgt_sentences; check original.
            tgt_raw = tgt_raw_sentences[i] if i < len(tgt_raw_sentences) else ""
            tgt_stripped = tgt_raw.rstrip()
            if not tgt_stripped or tgt_stripped[-1] not in _ZH_TERMINALS:
                out.append(Finding(
                    category=self.category,
                    severity=Severity.LOW,
                    segment_index=idx,
                    message=(
                        f"Source sentence {i} ends with '{en_terminal}' but "
                        f"target sentence {i} lacks a CJK terminal mark "
                        f"(expected one of 。？！)."
                    ),
                    source_text=raw_src.strip(),
                    target_text=tgt_raw.strip(),
                    snippet=zh_expected,
                ))
        return out

    # ------------------------------------------------------------------
    # STRICT helper
    # ------------------------------------------------------------------

    def _check_mark_presence(self, src_text: str, tgt_text: str, idx: int) -> list[Finding]:
        """For each source sentence, every EN punctuation mark that has a ZH
        equivalent should appear (as its mapped form) in the corresponding
        target sentence.
        """
        src_raw = _raw_sentences_en(src_text)
        tgt_raw = _raw_sentences_zh(tgt_text)
        out: list[Finding] = []

        for i, s_sent in enumerate(src_raw):
            if i >= len(tgt_raw):
                break
            t_sent = tgt_raw[i]
            for en_mark, zh_mark in EN_TO_ZH.items():
                if en_mark not in s_sent:
                    continue
                if zh_mark not in t_sent:
                    out.append(Finding(
                        category=self.category,
                        severity=Severity.LOW,
                        segment_index=idx,
                        message=(
                            f"Source sentence {i} contains '{en_mark}' but "
                            f"target sentence {i} is missing the expected "
                            f"ZH equivalent '{zh_mark}'."
                        ),
                        source_text=s_sent.strip(),
                        target_text=t_sent.strip(),
                        snippet=en_mark,
                    ))
        return out


# ---------------------------------------------------------------------------
# Internal sentence-splitting helpers that PRESERVE the terminal marks
# ---------------------------------------------------------------------------

import re as _re

_EN_SPLIT_PRESERVE = _re.compile(r"(?<=[.?!])\s+")
_ZH_SPLIT_PRESERVE = _re.compile(r"(?<=[。？！])")


def _raw_sentences_en(text: str) -> list[str]:
    """Split on EN terminals, keeping the terminal inside the preceding chunk."""
    if not text:
        return []
    parts = _EN_SPLIT_PRESERVE.split(text)
    return [p for p in parts if p.strip()]


def _raw_sentences_zh(text: str) -> list[str]:
    """Split on ZH terminals, keeping the terminal inside the preceding chunk."""
    if not text:
        return []
    parts = _ZH_SPLIT_PRESERVE.split(text)
    return [p for p in parts if p.strip()]
