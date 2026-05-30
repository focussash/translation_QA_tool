"""tqa.checks.numbers — NumbersCheck: verify numeric tokens are preserved.

Structurally conforms to tqa.checks.base.SegmentCheck (Protocol).
Do NOT subclass SegmentCheck; just match its structural shape.
"""
from __future__ import annotations

from collections import Counter

from tqa.config import Config
from tqa.extract.numbers_extract import NumToken, extract_numbers
from tqa.models import Category, Finding, SegmentPair, Severity


class NumbersCheck:
    """Check that every numeric token in the source appears in the target."""

    name: str = "numbers"
    category: Category = Category.NUMBERS

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        src_tokens = extract_numbers(pair.source.text)
        tgt_tokens = extract_numbers(pair.target.text)

        # Build multisets keyed by (value, sign, is_plus_minus)
        def sig(tok: NumToken) -> tuple[float, int, bool]:
            return (tok.value, tok.sign, tok.is_plus_minus)

        src_counts: Counter[tuple[float, int, bool]] = Counter(sig(t) for t in src_tokens)
        tgt_counts: Counter[tuple[float, int, bool]] = Counter(sig(t) for t in tgt_tokens)

        findings: list[Finding] = []
        idx = pair.target.index

        # Source tokens missing/under-represented in target
        for signature, src_cnt in src_counts.items():
            tgt_cnt = tgt_counts.get(signature, 0)
            shortage = src_cnt - tgt_cnt
            if shortage > 0:
                # Find a representative raw string from source tokens
                raw = next(
                    t.raw for t in src_tokens if sig(t) == signature
                )
                for _ in range(shortage):
                    findings.append(Finding(
                        category=Category.NUMBERS,
                        severity=Severity.HIGH,
                        segment_index=idx,
                        message=f"Source number '{raw}' is missing or altered in translation.",
                        source_text=raw,
                        target_text="",
                        snippet="",
                    ))

        # Target tokens extra/not in source
        for signature, tgt_cnt in tgt_counts.items():
            src_cnt = src_counts.get(signature, 0)
            excess = tgt_cnt - src_cnt
            if excess > 0:
                raw = next(
                    t.raw for t in tgt_tokens if sig(t) == signature
                )
                for _ in range(excess):
                    findings.append(Finding(
                        category=Category.NUMBERS,
                        severity=Severity.HIGH,
                        segment_index=idx,
                        message=f"Target number '{raw}' has no counterpart in source.",
                        source_text="",
                        target_text=raw,
                        snippet=raw,
                    ))

        return findings
