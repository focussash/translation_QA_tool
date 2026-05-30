"""tqa.io.glossary — Load a translation glossary from CSV, XLSX, or TXT.

Public API:
    TermBase     — dataclass holding the loaded entries
    load_glossary(path: str) -> TermBase
"""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TermBase:
    """Container for glossary entries.

    Attributes:
        entries: list of ``(en_term, frozenset_of_zh_renderings)`` pairs.
                 Each en_term appears exactly once; all known zh renderings
                 are collapsed into one frozenset.
    """
    entries: list[tuple[str, frozenset[str]]]


def load_glossary(path: str) -> TermBase:
    """Load a glossary from *path* and return a :class:`TermBase`.

    Supported formats (by file extension, case-insensitive):
      - ``.csv``  — must have a header row with columns ``en`` and ``zh``
                    (first two columns used; header row is skipped)
      - ``.xlsx`` — read with openpyxl; first two columns are en and zh;
                    first row treated as header and skipped
      - ``.txt``  — tab- or comma-separated; no header; first field = en,
                    second field = zh

    Multiple rows with the same en term have their zh values merged into
    a single frozenset.

    Raises:
        ValueError: if the file extension is not supported.
        FileNotFoundError: if *path* does not exist.
    """
    suffix = Path(path).suffix.lower()

    if suffix == ".csv":
        raw = _load_csv(path)
    elif suffix == ".xlsx":
        raw = _load_xlsx(path)
    elif suffix == ".txt":
        raw = _load_txt(path)
    else:
        raise ValueError(
            f"Unsupported glossary format {suffix!r}. "
            "Supported: .csv, .xlsx, .txt"
        )

    return _build_termbase(raw)


# ---------------------------------------------------------------------------
# Format-specific loaders — each returns list[tuple[str, str]]
# ---------------------------------------------------------------------------

def _load_csv(path: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)  # skip header row
        for row in reader:
            if len(row) < 2:
                continue
            en, zh = row[0].strip(), row[1].strip()
            if en and zh:
                pairs.append((en, zh))
    return pairs


def _load_xlsx(path: str) -> list[tuple[str, str]]:
    import openpyxl

    pairs: list[tuple[str, str]] = []
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = iter(ws.rows)
    next(rows, None)  # skip header row
    for row in rows:
        if len(row) < 2:
            continue
        en = str(row[0].value or "").strip()
        zh = str(row[1].value or "").strip()
        if en and zh:
            pairs.append((en, zh))
    wb.close()
    return pairs


def _load_txt(path: str) -> list[tuple[str, str]]:
    """Tab- or comma-separated; no header; first field = en, second = zh."""
    pairs: list[tuple[str, str]] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n\r")
            if not line.strip():
                continue
            # Prefer tab separator, fall back to comma
            if "\t" in line:
                parts = line.split("\t", 1)
            else:
                parts = line.split(",", 1)
            if len(parts) < 2:
                continue
            en, zh = parts[0].strip(), parts[1].strip()
            if en and zh:
                pairs.append((en, zh))
    return pairs


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

def _build_termbase(raw: list[tuple[str, str]]) -> TermBase:
    """Collapse multiple (en, zh) pairs with the same en into one frozenset."""
    grouped: dict[str, set[str]] = defaultdict(set)
    # Preserve insertion order of first-seen en terms
    order: list[str] = []
    for en, zh in raw:
        if en not in grouped:
            order.append(en)
        grouped[en].add(zh)

    entries = [(en, frozenset(grouped[en])) for en in order]
    return TermBase(entries=entries)
