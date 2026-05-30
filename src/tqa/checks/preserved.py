"""tqa.checks.preserved — PreservedCheck: verify ALL-CAPS tokens are kept.

Structurally conforms to tqa.checks.base.SegmentCheck (Protocol).
Do NOT subclass SegmentCheck; just match its structural shape.
"""
from __future__ import annotations

from tqa.config import Config
from tqa.extract.tokens import extract_preserved
from tqa.models import Category, Finding, SegmentPair, Severity


class PreservedCheck:
    """Check that ALL-CAPS tokens from source appear verbatim in target."""

    name: str = "preserved"
    category: Category = Category.PRESERVED

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        tokens = extract_preserved(
            pair.source.text,
            cfg.preserved_min_len,
            cfg.preserved_whitelist,
        )

        findings: list[Finding] = []
        idx = pair.target.index

        for token in tokens:
            if token not in pair.target.text:
                findings.append(Finding(
                    category=Category.PRESERVED,
                    severity=Severity.MEDIUM,
                    segment_index=idx,
                    message=f"Preserved string '{token}' is missing or altered in translation.",
                    source_text=token,
                    target_text="",
                    snippet="",
                ))

        return findings
