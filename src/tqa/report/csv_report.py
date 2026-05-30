"""tqa.report.csv_report — CSV export for QA findings.

Writes a UTF-8 CSV with a fixed 9-column header followed by one row per
finding.  Uses only stdlib ``csv``; no external dependencies.
"""
from __future__ import annotations

import csv

from tqa.engine import QaResult

_HEADER = [
    "id",
    "category",
    "severity",
    "segment_index",
    "source_text",
    "target_text",
    "snippet",
    "confidence",
    "message",
]


def write_csv(result: QaResult, out_path: str) -> None:
    """Write *result* findings to a CSV file at *out_path*.

    The file is created (or overwritten) in UTF-8 with ``newline=""`` as
    required by the stdlib ``csv`` module on all platforms.
    """
    with open(out_path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(_HEADER)
        for f in result.findings:
            writer.writerow([
                f.id,
                f.category.value,
                f.severity.value,
                f.segment_index,
                f.source_text,
                f.target_text,
                f.snippet,
                f.confidence,
                f.message,
            ])
