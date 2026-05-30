"""tqa.engine — pipeline orchestration.

Wires reading, alignment, normalization, and all checks into a single
deterministic pass producing a :class:`QaResult`.

Check assembly is explicit and lives here (checks do NOT self-register):
two module-level lists fix the running order. Combined with ordered pairs
and append-order finding collection, ids and ordering are reproducible.
"""
from __future__ import annotations

from dataclasses import dataclass

from tqa.align.aligner import align
from tqa.align.normalize import normalize
from tqa.config import Config
from tqa.io.reader import read_document
from tqa.models import Category, Document, Finding, SegmentPair, Severity

from tqa.checks.numbers import NumbersCheck
from tqa.checks.dates import DatesCheck
from tqa.checks.preserved import PreservedCheck
from tqa.checks.punctuation import PunctuationCheck
from tqa.checks.formatting import FormattingCheck
from tqa.checks.links import LinksCheck
from tqa.checks.terminology import TerminologyCheck


# Explicit, fixed-order assembly. Order determines finding collection order.
SEGMENT_CHECKS = [
    NumbersCheck(),
    DatesCheck(),
    PreservedCheck(),
    PunctuationCheck(),
    FormattingCheck(),
]
DOCUMENT_CHECKS = [
    LinksCheck(),
    TerminologyCheck(),
]


@dataclass
class QaResult:
    findings: list[Finding]
    pairs: list[SegmentPair]
    target_doc: Document
    summary: dict[str, int]


def _enabled(cfg: Config, name: str) -> bool:
    """Return whether check *name* is enabled (default True if key missing)."""
    check_cfg = cfg.checks.get(name)
    return True if check_cfg is None else check_cfg.enabled


def run_checks(src_doc: Document, tgt_doc: Document, cfg: Config) -> QaResult:
    """Run the full QA pipeline over two in-memory documents."""
    pairs, align_findings = align(src_doc, tgt_doc, cfg)

    findings: list[Finding] = list(align_findings)

    # Per-segment checks: each enabled check over every pair, in order.
    for check in SEGMENT_CHECKS:
        if not _enabled(cfg, check.name):
            continue
        for pair in pairs:
            findings.extend(check.run(pair, cfg))

    # Document-level checks need normalized docs so indices line up with pairs.
    # NOTE: align() also normalizes internally; re-normalizing here is safe ONLY
    # because normalize() is a pure, idempotent function (no mutation/side effects),
    # so these segments are content-identical to the ones inside `pairs`. If
    # normalize() ever gains state, have align() return its normalized docs instead.
    src_norm = normalize(src_doc, cfg)
    tgt_norm = normalize(tgt_doc, cfg)
    for check in DOCUMENT_CHECKS:
        if not _enabled(cfg, check.name):
            continue
        findings.extend(check.run(src_norm, tgt_norm, pairs, cfg))

    # Assign sequential ids in collection order.
    for i, finding in enumerate(findings, start=1):
        finding.id = f"F{i:04d}"

    summary = _build_summary(findings)

    return QaResult(
        findings=findings,
        pairs=pairs,
        target_doc=tgt_norm,
        summary=summary,
    )


def _build_summary(findings: list[Finding]) -> dict[str, int]:
    """Build summary counts: total, per-category, and per-severity."""
    summary: dict[str, int] = {"total": len(findings)}
    for finding in findings:
        cat = finding.category.value
        sev = finding.severity.value
        summary[cat] = summary.get(cat, 0) + 1
        summary[sev] = summary.get(sev, 0) + 1
    return summary


def run_qa(source_path: str, target_path: str, cfg: Config) -> QaResult:
    """Read both documents from disk, then run the full QA pipeline."""
    src_doc = read_document(source_path)
    tgt_doc = read_document(target_path)
    return run_checks(src_doc, tgt_doc, cfg)
