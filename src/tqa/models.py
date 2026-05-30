"""tqa.models — Core data contracts for the translation QA tool.

All dataclasses defined here are the foundational data transfer objects
that every other module depends on. Field names and types must not be changed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Category(Enum):
    NUMBERS = "numbers"
    DATES = "dates"
    PRESERVED = "preserved"
    TERMINOLOGY = "terminology"
    PUNCTUATION = "punctuation"
    FORMATTING = "formatting"
    LINKS = "links"
    ALIGNMENT = "alignment"


@dataclass(frozen=True)
class RunFmt:
    bold: bool = False
    italic: bool = False
    underline: bool = False
    superscript: bool = False
    subscript: bool = False


@dataclass
class Run:
    text: str
    fmt: RunFmt = field(default_factory=RunFmt)


@dataclass
class Link:
    kind: str           # "hyperlink" | "internal" | "crossref"
    display: str        # visible text
    target: str         # URL (external) or anchor/bookmark name (internal)
    is_internal: bool


@dataclass
class Segment:
    index: int                      # normalized paragraph index (0-based)
    runs: list[Run]
    links: list[Link] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


@dataclass
class Document:
    segments: list[Segment]
    bookmarks: set[str] = field(default_factory=set)  # anchors DEFINED in this doc
    source_type: str = "docx"                         # "docx" | "pdf"


@dataclass
class SegmentPair:
    source: Segment
    target: Segment
    confidence: float = 1.0     # 1.0 for exact 1:1; <1.0 for fuzzy matches
    heuristic: bool = False     # True when produced by fuzzy alignment


@dataclass
class Finding:
    category: Category
    severity: Severity
    segment_index: int
    message: str                # human-readable explanation (report)
    source_text: str = ""
    target_text: str = ""
    snippet: str = ""           # offending substring in target (for highlight)
    confidence: float = 1.0
    id: str = ""                # assigned by engine, e.g. "F0007"
