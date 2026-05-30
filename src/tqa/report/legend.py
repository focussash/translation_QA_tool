"""tqa.report.legend — Category legend metadata for reports.

Provides a single function that maps each QA category to its highlight color
and a human-readable label, driven by the active Config.
"""
from __future__ import annotations

from tqa.config import Config

# Fixed display order and human labels for every Category value.
_HUMAN_LABELS: dict[str, str] = {
    "numbers":     "Numbers & signs",
    "dates":       "Dates",
    "preserved":   "Preserved strings",
    "terminology": "Terminology",
    "punctuation": "Punctuation",
    "formatting":  "Formatting",
    "links":       "Links",
    "alignment":   "Alignment",
}


def legend_rows(cfg: Config) -> list[tuple[str, str, str]]:
    """Return legend rows for all 8 categories.

    Each row is ``(category_value, color_name, human_label)`` where
    *color_name* is the WD_COLOR_INDEX member name from ``cfg.highlight_colors``
    (e.g. ``"YELLOW"``).
    """
    rows: list[tuple[str, str, str]] = []
    for cat_value, label in _HUMAN_LABELS.items():
        color_name = cfg.highlight_colors.get(cat_value, "YELLOW")
        rows.append((cat_value, color_name, label))
    return rows
