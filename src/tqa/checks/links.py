"""tqa.checks.links — LinksCheck: document-level hyperlink and anchor QA.

Implements DocumentCheck (structural, not inherited).
Severity: HIGH.  Category: LINKS.

Three sub-checks:
  1. broken internal: internal link whose target bookmark is absent in tgt.
  2. dropped/added: segment pair where link counts differ.
  3. altered URL: external URL in source missing from target.
"""
from __future__ import annotations

from tqa.config import Config
from tqa.models import Category, Document, Finding, SegmentPair, Severity


class LinksCheck:
    """DocumentCheck for link integrity in ZH translation documents."""

    name: str = "links"
    category: Category = Category.LINKS

    def run(
        self,
        src: Document,
        tgt: Document,
        pairs: list[SegmentPair],
        cfg: Config,
    ) -> list[Finding]:
        findings: list[Finding] = []
        findings.extend(self._check_broken_internal(tgt))
        findings.extend(self._check_link_counts(pairs))
        findings.extend(self._check_altered_urls(pairs))
        return findings

    # ------------------------------------------------------------------
    # Sub-checks
    # ------------------------------------------------------------------

    def _check_broken_internal(self, tgt: Document) -> list[Finding]:
        """Flag internal links whose target bookmark is not defined in tgt."""
        out: list[Finding] = []
        for segment in tgt.segments:
            for link in segment.links:
                if link.is_internal and link.target not in tgt.bookmarks:
                    out.append(Finding(
                        category=self.category,
                        severity=Severity.HIGH,
                        segment_index=segment.index,
                        message=(
                            f"Internal link '{link.display}' points to "
                            f"'{link.target}' which is not defined in the "
                            f"target document's bookmarks."
                        ),
                        target_text=link.display,
                        snippet=link.display,
                    ))
        return out

    def _check_link_counts(self, pairs: list[SegmentPair]) -> list[Finding]:
        """Flag segment pairs where the number of links differs."""
        out: list[Finding] = []
        for pair in pairs:
            src_count = len(pair.source.links)
            tgt_count = len(pair.target.links)
            if src_count != tgt_count:
                out.append(Finding(
                    category=self.category,
                    severity=Severity.HIGH,
                    segment_index=pair.target.index,
                    message=(
                        f"Link count mismatch: source has {src_count} link(s), "
                        f"target has {tgt_count} link(s)."
                    ),
                    source_text=pair.source.text,
                    target_text=pair.target.text,
                ))
        return out

    def _check_altered_urls(self, pairs: list[SegmentPair]) -> list[Finding]:
        """Flag external URLs present in source but absent in target."""
        out: list[Finding] = []
        for pair in pairs:
            src_external = {
                lnk.target for lnk in pair.source.links if not lnk.is_internal
            }
            tgt_external = {
                lnk.target for lnk in pair.target.links if not lnk.is_internal
            }
            for missing_url in sorted(src_external - tgt_external):
                out.append(Finding(
                    category=self.category,
                    severity=Severity.HIGH,
                    segment_index=pair.target.index,
                    message=(
                        f"External URL '{missing_url}' present in source "
                        f"is missing from the target segment."
                    ),
                    source_text=pair.source.text,
                    target_text=pair.target.text,
                    snippet=missing_url,
                ))
        return out
