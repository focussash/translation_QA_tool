"""tqa.checks.terminology — TerminologyCheck (a DocumentCheck).

Structurally conforms to tqa.checks.base.DocumentCheck (Protocol).
Do NOT subclass DocumentCheck; just match its structural shape.

Three modes:

- **Mode A** (``cfg.glossary_path`` set): full glossary lookup. For each
  aligned pair and each glossary entry, if the English term occurs in the
  source text but none of its acceptable Chinese renderings occur in the
  target text, flag it. This is the deterministic workhorse.

- **Mode B** (no glossary): repeated-source-text consistency. If the SAME
  normalized source segment text occurs in multiple aligned pairs but its
  target renderings differ, flag it once. (This catches the same sentence /
  heading translated two different ways.) No per-word term extraction is
  attempted — that semantic judgment is deferred to Mode C.

- **Mode C** (local-LLM placeholder): wired via :class:`NullTermJudge` but
  inert by default, so results stay deterministic and LLM-free.
"""
from __future__ import annotations

from tqa.config import Config
from tqa.io.glossary import load_glossary
from tqa.llm.terminology_llm import NullTermJudge
from tqa.models import Category, Document, Finding, SegmentPair, Severity


class TerminologyCheck:
    """Glossary lookup (Mode A) + repeated-source consistency (Mode B)."""

    name: str = "terminology"
    category: Category = Category.TERMINOLOGY

    def __init__(self) -> None:
        # Mode C placeholder: wired but inert. Never consulted to alter
        # results by default, so the check stays deterministic and LLM-free.
        self._judge = NullTermJudge()

    def run(
        self,
        src: Document,
        tgt: Document,
        pairs: list[SegmentPair],
        cfg: Config,
    ) -> list[Finding]:
        if cfg.glossary_path:
            return self._run_glossary(pairs, cfg)
        return self._run_consistency(pairs)

    # ------------------------------------------------------------------
    # Mode A — glossary lookup
    # ------------------------------------------------------------------
    def _run_glossary(self, pairs: list[SegmentPair], cfg: Config) -> list[Finding]:
        tb = load_glossary(cfg.glossary_path)
        findings: list[Finding] = []

        for pair in pairs:
            source_lower = pair.source.text.lower()
            target_text = pair.target.text
            for en, zh_set in tb.entries:
                if en.lower() not in source_lower:
                    continue
                if any(zh in target_text for zh in zh_set):
                    continue
                expected = "、".join(sorted(zh_set))
                findings.append(Finding(
                    category=Category.TERMINOLOGY,
                    severity=Severity.MEDIUM,
                    segment_index=pair.target.index,
                    message=(
                        f"Glossary term '{en}' is not rendered with an "
                        f"expected translation (expected one of: {expected})."
                    ),
                    source_text=en,
                    target_text="",
                    snippet="",
                ))

        return findings

    # ------------------------------------------------------------------
    # Mode B — repeated-source-text consistency
    # ------------------------------------------------------------------
    def _run_consistency(self, pairs: list[SegmentPair]) -> list[Finding]:
        # Group pairs by normalized source text, preserving first-seen order.
        groups: dict[str, list[SegmentPair]] = {}
        order: list[str] = []
        for pair in pairs:
            key = pair.source.text.strip().casefold()
            if not key:
                continue
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(pair)

        findings: list[Finding] = []
        for key in order:
            members = groups[key]
            if len(members) < 2:
                continue
            targets = [m.target.text.strip() for m in members]
            if len(set(targets)) <= 1:
                continue  # consistent repeats — no finding

            indices = sorted({m.target.index for m in members})
            renderings = "、".join(sorted(set(targets)))
            findings.append(Finding(
                category=Category.TERMINOLOGY,
                severity=Severity.MEDIUM,
                segment_index=members[0].target.index,
                message=(
                    "The same source text is translated inconsistently across "
                    f"segments {indices}: differing renderings: {renderings}."
                ),
                source_text=members[0].source.text,
                target_text="",
                snippet="",
            ))

        return findings
