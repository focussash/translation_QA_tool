# Translation QA Tool — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan subproject-by-subproject. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **This is a PLAN, not code.** No implementation has been written yet.
> Source of truth for *what* to build: `../REQUIREMENTS.md`. This document defines *how* and in *what order*.

**Goal:** Build a local, fully-offline EN→ZH translation QA tool that compares an English source against a Chinese target Word document, flags suspected errors (numbers/signs, dates, preserved uppercase strings, terminology consistency, punctuation, formatting, links), highlights them in a copy of the target `.docx`, and emits a standalone HTML/CSV report.

**Architecture:** A UI-agnostic **core library** (`src/tqa/`) does all work: read → align → run independent check modules → produce findings → render outputs. A thin **CLI** (`main.py` + `src/tqa/cli.py`) wires the core. A future GUI reuses the core unchanged (REQUIREMENTS NFR-3). Each check is an isolated module behind a common interface (NFR-4). No network calls anywhere (NFR-1/2).

**Tech Stack:** Python 3.13 · `python-docx` (docx read/write, runs, highlight, links, bookmarks) · `pdfplumber` (text-PDF extraction) · `openpyxl` + stdlib `csv` (glossary) · `python-dateutil` (date parsing) · `cn2an` (Chinese-numeral parsing) · `jinja2` (HTML report) · stdlib `tomllib`/`argparse`/`csv` · `pytest` (tests). All installable offline; zero runtime network use.

---

## How to run things

```
# Python interpreter (RESOLVED — shared biomotum env):
E:\MiniConda\envs\biomotum\python.exe

# Run the app:
"E:\MiniConda\envs\biomotum\python.exe" main.py --source <src.docx|src.pdf> --target <tgt.docx> --out <outdir>

# Run tests:
"E:\MiniConda\envs\biomotum\python.exe" -m pytest tests/ -v
```

---

## Environment (RESOLVED)

Reuse the existing **shared** conda env `E:\MiniConda\envs\biomotum` (Python 3.13.1) — it
already holds most common deps and the user is conserving disk space.

**Guard:** `biomotum` is shared with an unrelated project. **Do NOT uninstall/upgrade/downgrade
existing packages.** In SP-0, only `pip install` the additions this tool needs (all pure-Python,
small): `python-docx pdfplumber openpyxl python-dateutil cn2an jinja2` (`pytest` already present).

---

## Target File Structure

Build inside-out (models → io → align → extract → checks → engine → output → cli). Each file = one responsibility.

```
translation_QA_tool/
  main.py                      # CLI entry point (thin: calls src/tqa/cli.py)
  pyproject.toml               # project metadata + deps (or requirements.txt)
  REQUIREMENTS.md              # the spec (already written)
  claude-memory/
    DEVELOPMENT_PLAN.md        # this file
    achievements.md            # progress log (update after EVERY substep)
  src/tqa/
    __init__.py
    cli.py                     # argparse; maps args -> Config; calls engine; writes outputs
    config.py                  # Config + CheckCfg dataclasses; load TOML / defaults
    models.py                  # Severity, Category, RunFmt, Run, Link, Segment, Document, SegmentPair, Finding
    engine.py                  # orchestration: read -> align -> checks -> QaResult
    io/
      __init__.py
      reader.py                # dispatch by extension; scanned-PDF guard
      docx_reader.py           # .docx -> Document (runs+formatting, links, bookmarks)
      pdf_reader.py            # text .pdf -> Document (best-effort formatting)
      glossary.py              # csv/xlsx/txt -> TermBase
    align/
      __init__.py
      normalize.py             # paragraph normalization (drop empties, etc.)
      aligner.py               # strict + fuzzy -> (list[SegmentPair], list[Finding])
    extract/
      __init__.py
      numbers_extract.py       # numbers + signs (EN digits + Chinese numerals via cn2an)
      dates_extract.py         # date parsing -> normalized (y,m,d) values
      tokens.py                # preserved/uppercase token extraction
      sentences.py             # EN + ZH sentence splitting
      punctuation_map.py       # EN<->ZH punctuation equivalence map + helpers
    checks/
      __init__.py
      base.py                  # SegmentCheck / DocumentCheck protocols; registry
      numbers.py               # FR-1
      dates.py                 # FR-2
      preserved.py             # FR-3
      terminology.py           # FR-4 (mode A glossary + mode B self-consistency)
      punctuation.py           # FR-5 (loose/medium/strict)
      formatting.py            # FR-6 (anchor + paragraph fallback)
      links.py                 # FR-7
    llm/
      __init__.py
      terminology_llm.py       # FR-4 Mode C placeholder (local LLM interface, stub)
    report/
      __init__.py
      highlighter.py           # write highlighted target .docx copy
      html_report.py           # jinja2 HTML report
      csv_report.py            # CSV export
      legend.py                # category->color legend data
  tests/
    conftest.py
    fixtures/                  # tiny sample .docx/.pdf/.csv built by fixture scripts
    ...                        # mirrors src/tqa structure
```

---

## Core Data-Model Contracts (locked here; later tasks must match these names/signatures)

`src/tqa/models.py`:

```python
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class Severity(Enum):
    HIGH = "high"; MEDIUM = "medium"; LOW = "low"

class Category(Enum):
    NUMBERS = "numbers"; DATES = "dates"; PRESERVED = "preserved"
    TERMINOLOGY = "terminology"; PUNCTUATION = "punctuation"
    FORMATTING = "formatting"; LINKS = "links"; ALIGNMENT = "alignment"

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
    kind: str            # "hyperlink" | "internal" | "crossref"
    display: str         # visible text
    target: str          # URL (external) or anchor/bookmark name (internal)
    is_internal: bool

@dataclass
class Segment:
    index: int                       # normalized paragraph index (0-based)
    runs: list[Run]
    links: list[Link] = field(default_factory=list)
    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)

@dataclass
class Document:
    segments: list[Segment]
    bookmarks: set[str] = field(default_factory=set)   # anchors DEFINED in this doc
    source_type: str = "docx"                          # "docx" | "pdf"

@dataclass
class SegmentPair:
    source: Segment
    target: Segment
    confidence: float = 1.0          # 1.0 for exact 1:1; <1.0 for fuzzy matches
    heuristic: bool = False          # True when produced by fuzzy alignment

@dataclass
class Finding:
    category: Category
    severity: Severity
    segment_index: int
    message: str                     # human-readable explanation (report)
    source_text: str = ""
    target_text: str = ""
    snippet: str = ""                # offending substring in target (for highlight)
    confidence: float = 1.0
    id: str = ""                     # assigned by engine, e.g. "F0007"
```

`src/tqa/checks/base.py`:

```python
from typing import Protocol, runtime_checkable
from tqa.models import Category, Finding, SegmentPair, Document
from tqa.config import Config

@runtime_checkable
class SegmentCheck(Protocol):
    name: str
    category: Category
    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]: ...

@runtime_checkable
class DocumentCheck(Protocol):
    name: str
    category: Category
    def run(self, src: Document, tgt: Document,
            pairs: list[SegmentPair], cfg: Config) -> list[Finding]: ...
```

`src/tqa/config.py` (key shape; defaults enforce REQUIREMENTS: punctuation=strict, formatting=medium):

```python
@dataclass
class CheckCfg:
    enabled: bool = True
    strictness: str = "medium"       # only used by punctuation/formatting

@dataclass
class Config:
    checks: dict[str, CheckCfg]      # keyed by check name: numbers,dates,preserved,terminology,punctuation,formatting,links
    alignment_mode: str = "strict"   # "strict" | "fuzzy"   (REQUIREMENTS CFG-8)
    glossary_path: str | None = None
    preserved_min_len: int = 2
    preserved_whitelist: frozenset[str] = frozenset({"I", "A", "OK"})
    highlight_colors: dict[str, str] = field(default_factory=dict)  # category.value -> WD_COLOR_INDEX name
    punctuation_map: dict[str, str] = field(default_factory=dict)   # EN -> ZH

    @classmethod
    def default(cls) -> "Config": ...
    @classmethod
    def load(cls, path: str | None) -> "Config":   # TOML; missing -> default()
        ...
```

Default `checks`: all `enabled=True`; `punctuation.strictness="strict"`, `formatting.strictness="medium"`, others `"medium"` (unused).
Default `highlight_colors` (python-docx `WD_COLOR_INDEX`): numbers=`YELLOW`, dates=`TURQUOISE`, preserved=`PINK`, terminology=`BRIGHT_GREEN`, punctuation=`GRAY_25`, formatting=`VIOLET`, links=`RED`, alignment=`DARK_YELLOW`.

---

# Subprojects

**Execution policy (overrides individual steps below):**
- **No commits by the agent.** Every "commit" step in the tasks below means: **stop, run the
  full test suite, and hand off to the user to commit** (the message after "commit" is a
  *suggested* commit message for the user). The user makes all commits (per CLAUDE.md).
- **Waves, not strictly one-at-a-time.** Independent subprojects with disjoint files whose
  dependencies are already validated run **in parallel** within a wave (per CLAUDE.md):
  - **Wave 0 (solo):** SP-0 → SP-1
  - **Wave 1 (parallel):** SP-2 · SP-3 · SP-4
  - **Wave 2 (parallel):** SP-5 · SP-6 · SP-7 · SP-8
  - **Wave 3 (solo, sequential):** SP-9 → SP-10 → SP-11 → SP-12
  - Validate the whole wave; user commits; then next wave.

Each subproject is TDD: write failing test → run (fail) → minimal impl → run (pass) → hand off
for commit. Update `claude-memory/achievements.md` after **every substep**.

---

## SP-0 — Scaffolding & Environment

**Goal:** Working skeleton: env decided & deps installed, package importable, pytest runs, `main.py --help` works.

**Files:** Create `main.py`, `pyproject.toml`, `src/tqa/__init__.py`, `tests/conftest.py`, all package `__init__.py`.

- [ ] Confirm `biomotum` env present; install **only the missing** deps (do not touch existing packages): `"E:\MiniConda\envs\biomotum\python.exe" -m pip install python-docx pdfplumber openpyxl python-dateutil cn2an jinja2`.
- [ ] `pyproject.toml` with `[project]` name `tqa`, deps listed, and `[tool.pytest.ini_options] pythonpath = ["src"]` so `import tqa` works from `tests/`.
- [ ] `main.py`: minimal `argparse` that prints help and exits (real wiring lands in SP-11).
- [ ] **Test (smoke):** `tests/test_smoke.py::test_import` does `import tqa` and asserts version string; `test_help` runs `main.py --help` via `subprocess` and asserts exit 0.
- [ ] Run `"<PYTHON>" -m pytest tests/ -v` → PASS. Run `"<PYTHON>" main.py --help` → exit 0.
- [ ] Update `CLAUDE.md` Environment/Overview to this project (separate confirmation — see end of plan).
- [ ] Commit: `chore: scaffold tqa package, env, pytest`.

**Acceptance:** `pytest` green; `import tqa` works; `main.py --help` exits 0.

---

## SP-1 — Core models & config

**Goal:** Lock the data contracts above and a loadable Config.

**Files:** Create `src/tqa/models.py`, `src/tqa/config.py`; tests `tests/test_models.py`, `tests/test_config.py`.

- [ ] **Test models:** construct a `Segment` from two `Run`s; assert `segment.text` concatenates; assert `RunFmt` is frozen/hashable; assert `Finding` defaults (`confidence==1.0`, `id==""`).
- [ ] Implement `models.py` exactly as the contract above.
- [ ] **Test config defaults:** `Config.default()` → all 7 checks enabled; `checks["punctuation"].strictness=="strict"`; `checks["formatting"].strictness=="medium"`; `alignment_mode=="strict"`.
- [ ] **Test config load:** write a temp TOML overriding `alignment_mode="fuzzy"` and disabling `links`; assert `Config.load(path)` reflects it and unspecified keys fall back to defaults.
- [ ] Implement `config.py`.
- [ ] Run tests → PASS. Commit: `feat: core models and config`.

**Acceptance:** models & config tests green; defaults match REQUIREMENTS.

---

## SP-2 — Readers (docx, pdf) & glossary

**Goal:** Turn input files into `Document`; load glossary into a `TermBase`.

**Files:** Create `src/tqa/io/reader.py`, `docx_reader.py`, `pdf_reader.py`, `glossary.py`; fixtures under `tests/fixtures/` built by a small `tests/fixtures/build_fixtures.py` (uses python-docx to generate `.docx`; a checked-in tiny text PDF for pdf tests); tests `tests/io/test_docx_reader.py`, `test_pdf_reader.py`, `test_reader_dispatch.py`, `test_glossary.py`.

**Key responsibilities / signatures:**
```python
# reader.py
def read_document(path: str) -> Document            # dispatch by extension
class ScannedPdfError(Exception): ...               # raised when PDF has no extractable text
class UnsupportedFileError(Exception): ...

# docx_reader.py
def read_docx(path: str) -> Document
#   - one Segment per paragraph (pre-normalization); index assigned later by normalize
#   - Run.fmt from run.font: bold, italic, underline; superscript/subscript from
#     run.font.superscript / run.font.subscript (or vertAlign in run._element)
#   - links: w:hyperlink elements -> Link(kind="hyperlink", is_internal = has w:anchor not r:id)
#     internal anchors via w:anchor; external via relationship target (r:id)
#   - bookmarks: collect w:bookmarkStart names into Document.bookmarks

# pdf_reader.py
def read_pdf(path: str) -> Document
#   - pdfplumber: if total extracted text is empty/whitespace -> raise ScannedPdfError
#   - paragraph segmentation heuristic: split on blank lines / large y-gaps
#   - best-effort fmt: bold/italic from char fontname (contains "Bold"/"Italic");
#     superscript/subscript via char size + vertical offset heuristic (documented as best-effort)
#   - no links/bookmarks from PDF (Document.bookmarks empty)

# glossary.py
@dataclass
class TermBase:
    entries: list[tuple[str, frozenset[str]]]   # (en_term, {acceptable zh renderings})
def load_glossary(path: str) -> TermBase        # .csv/.xlsx/.txt (tab or comma)
```

**Concrete tests (examples):**
- docx: fixture paragraph "The CO2 level" with run "2" subscript → reader yields a `Run(text="2", fmt=RunFmt(subscript=True))`.
- docx: fixture with an internal hyperlink to bookmark `sec1` → `Link(is_internal=True, target="sec1")`; and a bookmark `sec1` → in `Document.bookmarks`.
- pdf: text fixture → ≥1 segment with expected text; empty/scanned fixture → `read_pdf` raises `ScannedPdfError`.
- reader dispatch: `.docx`→docx path, `.pdf`→pdf path, `.txt`→`UnsupportedFileError`.
- glossary csv `en,zh` rows incl. one en mapped to two zh → `TermBase` has that en with a 2-element frozenset.

- [ ] Write the fixture builder + failing tests, run (fail), implement readers, run (pass), commit per file group.

**Acceptance:** readers produce correct `Document`s incl. formatting/links/bookmarks; scanned-PDF guard works; glossary loads all three formats.

---

## SP-3 — Normalization & alignment (strict + fuzzy)

**Goal:** Produce `list[SegmentPair]` honoring `alignment_mode`.

**Files:** Create `src/tqa/align/normalize.py`, `aligner.py`; tests `tests/align/test_normalize.py`, `test_aligner.py`.

**Signatures:**
```python
# normalize.py
def normalize(doc: Document, cfg: Config) -> Document
#   - drop empty/whitespace-only segments; reassign Segment.index 0..n-1 (REQUIREMENTS ALN-2)

# aligner.py
def align(src: Document, tgt: Document, cfg: Config) -> tuple[list[SegmentPair], list[Finding]]
#   - both normalized first
#   - if len(src)==len(tgt): straight 1:1 pairs (confidence=1.0), no findings
#   - else if cfg.alignment_mode == "strict":
#         return ([], [Finding(category=ALIGNMENT, severity=HIGH, segment_index=<first divergence>,
#                              message="Paragraph counts differ: src=N tgt=M; alignment-dependent checks skipped")])
#   - else ("fuzzy"): anchor-based best-guess (shared numbers / preserved-uppercase tokens +
#         monotonic position); produce pairs with confidence<1.0, heuristic=True, plus an
#         informational ALIGNMENT finding listing heuristically matched indices
```

**Concrete tests:**
- equal counts (3/3) → 3 pairs, all `confidence==1.0`, `heuristic==False`, no findings.
- unequal (3/2) + `strict` → 0 pairs, exactly 1 ALIGNMENT finding (severity HIGH), message names counts.
- unequal (3/2) + `fuzzy` where src[0] and tgt[0] share "2024" and src[2]/tgt[1] share "ABC" → pairs are anchored correctly, each `heuristic==True`, plus 1 informational ALIGNMENT finding.

- [ ] Failing tests → implement → pass → commit `feat: normalization and strict/fuzzy alignment`.

**Acceptance:** all three alignment behaviors match REQUIREMENTS §5/CFG-8.

---

## SP-4 — Shared extractors (pure functions; heavy TDD)

**Goal:** Reusable, side-effect-free extractors the checks depend on.

**Files:** Create `src/tqa/extract/numbers_extract.py`, `dates_extract.py`, `tokens.py`, `sentences.py`, `punctuation_map.py`; tests mirror each.

**Signatures + sample test vectors:**
```python
# numbers_extract.py
@dataclass(frozen=True)
class NumToken:
    value: float          # normalized numeric value
    sign: int             # -1, 0(+/unsigned), or special; +/- both captured
    is_plus_minus: bool   # '±'
    raw: str
def extract_numbers(text: str) -> list[NumToken]
#   handles: 1,000 -> 1000.0 ; 12.5% -> 12.5 ; -3 -> value 3 sign -1 ; ±2 -> is_plus_minus
#   3–5 -> two tokens 3 and 5 ; Chinese: 三千 -> 3000 via cn2an ; 1.2e3 -> 1200
```
Tests: `"1,000"`→[1000.0]; `"-3 and ±2"`→ sign/plus_minus flags; `"三千"`→[3000.0]; `"3–5%"`→[3.0,5.0].

```python
# dates_extract.py
@dataclass(frozen=True)
class DateValue:
    year: int|None; month: int|None; day: int|None
def extract_dates(text: str) -> list[DateValue]
#   "January 5, 2020"->(2020,1,5) ; "2020年1月5日"->(2020,1,5) ; "2020-01-05"->(2020,1,5)
```
Tests assert the three forms above normalize equal.

```python
# tokens.py
def extract_preserved(text: str, min_len: int, whitelist: frozenset[str]) -> list[str]
#   ALL-CAPS tokens len>=min_len not in whitelist; keeps codes like "ISO9001"
```
Tests: `"NASA and ISO9001 OK"`, min_len=2, whitelist={"OK"} → ["NASA","ISO9001"].

```python
# sentences.py
def split_sentences_en(text: str) -> list[str]
def split_sentences_zh(text: str) -> list[str]   # split on 。？！ and pair with EN by order
```
Tests: EN 2-sentence string → 2; ZH `"你好。再见！"` → 2.

```python
# punctuation_map.py
EN_TO_ZH: dict[str,str]   # {".":"。", ",":"，", ";":"；", ":":"：", "?":"？", "!":"！", "(":"（", ")":"）", '"':'"', "—":"——", "...":"……"}
def is_fullwidth_expected_violation(zh_text: str) -> list[str]   # half-width punct inside CJK context
def paired_balance_errors(text: str) -> list[str]               # unbalanced ()[]（）「」""《》
```
Tests: `"他说,你好"` (half-width comma between CJK) → flagged; `"（abc"` → unbalanced.

- [ ] For each module: failing tests → implement → pass → commit. (5 commits.)

**Acceptance:** every extractor passes its vector tests.

---

## SP-5 — Checks batch 1: numbers (FR-1), dates (FR-2), preserved (FR-3)

**Goal:** First three per-segment checks.

**Files:** Create `src/tqa/checks/base.py` (protocols + registry), `numbers.py`, `dates.py`, `preserved.py`; tests each.

**Logic:**
- `numbers.py` (`category=NUMBERS, severity=HIGH`): compare multiset of `NumToken` values (and sign/plus_minus) between `pair.source` and `pair.target`. Finding when a value present in source missing in target (or changed), or a sign/± mismatch. `snippet` = the offending target number (or source number if missing).
- `dates.py` (`DATES, HIGH`): compare sets of `DateValue`; finding on value mismatch or dropped/added date.
- `preserved.py` (`PRESERVED, MEDIUM`): each preserved token from source must appear verbatim in target text; else finding with `snippet`=token.

**Concrete tests:** source "increase of 25%" / target "增加了 52%" → numbers finding (25 vs 52). source "on Jan 5, 2020" / target "在2020年1月6日" → dates finding. source "uses NASA data" / target "使用航天局数据" → preserved finding for "NASA".

- [ ] Per check: failing test → implement → pass → commit.

**Acceptance:** the three checks emit correct findings on the vectors; no findings on matching pairs.

---

## SP-6 — Checks batch 2: punctuation (FR-5), links (FR-7)

**Goal:** Punctuation (strict default) and link/anchor checks.

**Files:** Create `src/tqa/checks/punctuation.py`, `links.py`; tests each.

**Logic:**
- `punctuation.py` (`PUNCTUATION, LOW`): strictness from `cfg.checks["punctuation"].strictness`.
  - loose: `paired_balance_errors` + `is_fullwidth_expected_violation`.
  - medium: loose + per-sentence terminal punctuation presence (align EN/ZH sentences by order via `sentences.py`) + width consistency.
  - strict (default): medium + per-sentence punctuation correspondence using `EN_TO_ZH` (each source mark should have a counterpart; report extras/missing). Findings tagged with `confidence` lower for strict-only extras to reflect expected noise.
- `links.py` (`LINKS, HIGH`): this is a **DocumentCheck**.
  - broken internal: every internal `Link.target` in target must be in `tgt.bookmarks`; else finding.
  - dropped/added: per pair, compare count of links source vs target.
  - altered URL: per pair, external link targets in source vs target that should match; mismatch → finding.

**Concrete tests:** target "他说,你好（错" → punctuation: half-width comma + unbalanced paren. target with internal link to "sec9" not in bookmarks → links finding. pair where source has 1 hyperlink, target has 0 → dropped-link finding.

- [ ] Per check: failing test → implement → pass → commit.

**Acceptance:** punctuation respects strictness levels (strict by default); links detect broken/dropped/altered.

---

## SP-7 — Check: formatting (FR-6, medium default)

**Goal:** super/subscript/bold/italic/underline comparison, anchor-based with paragraph fallback.

**Files:** Create `src/tqa/checks/formatting.py`; tests `tests/checks/test_formatting.py`.

**Logic (`FORMATTING, MEDIUM`, strictness from config, default "medium"):**
- loose: per pair, compare the **set of formats present** (any run bold/italic/underline/superscript/subscript) in source vs target; finding at segment level if a format present in source is absent in target (or vice versa). `snippet=""` (paragraph-level).
- medium (default): loose + **anchors**: tokens appearing in both source and target (numbers, preserved-uppercase strings) are located; verify the anchored characters carry the same `RunFmt` flags on both sides; finding with `snippet`=anchor when they differ. Fall back to loose when no anchor locatable.
- strict: documented as not recommended; if selected, attempt run-by-run mapping (still anchor-guided) — same code path as medium but also flags presence/count diffs aggressively.

**Concrete tests:** source "x2" with "2" superscript / target "x2" with "2" normal, anchor "2" → formatting finding (superscript lost). source bold word, target nothing bold, no shared anchor → loose paragraph-level finding.

- [ ] Failing tests → implement → pass → commit `feat: formatting check (anchor + fallback)`.

**Acceptance:** anchored mismatches pinpointed; unanchored falls back to paragraph-level.

---

## SP-8 — Check: terminology (FR-4 modes A & B; C stub)

**Goal:** Glossary lookup + self-consistency; LLM placeholder.

**Files:** Create `src/tqa/checks/terminology.py`, `src/tqa/llm/terminology_llm.py`; tests each.

**Logic:**
- Mode A (`TERMINOLOGY, MEDIUM`, active when `cfg.glossary_path`): per pair, for each glossary `(en, {zh...})` whose `en` occurs in `pair.source.text`, require at least one acceptable `zh` in `pair.target.text`; else finding (snippet=en, message lists expected renderings).
- Mode B (default, no glossary): **DocumentCheck**. Identify recurring source terms (heuristic: repeated capitalized phrases / repeated salient tokens across ≥2 segments). For each, gather the candidate target rendering per occurrence (heuristic: positional/co-occurrence). If a term maps to >1 distinct rendering across the doc → finding (message lists the divergent renderings + segment indices). Documented best-effort.
- Mode C: `terminology_llm.py` defines `class LocalTermJudge(Protocol): def is_plausible(en: str, zh: str) -> bool` and a `NullTermJudge` stub returning `True` (no-op). Wired but disabled by default; no model, no network. Test asserts the stub is a no-op and the interface exists.

**Concrete tests:** glossary {"server":{"服务器"}}, pair source "the server" / target "这个服务端" → mode A finding. Mode B: term "Widget" rendered "小部件" in seg1 and "组件" in seg5 → one inconsistency finding naming both. Mode C: `NullTermJudge().is_plausible("a","b") is True`.

- [ ] Per piece: failing test → implement → pass → commit.

**Acceptance:** A flags wrong/missing glossary renderings; B flags inconsistent self-rendering; C stub present & inert.

---

## SP-9 — Engine orchestration

**Goal:** Wire read → align → checks → findings into one call.

**Files:** Create `src/tqa/engine.py`; tests `tests/test_engine.py`.

**Signature:**
```python
@dataclass
class QaResult:
    findings: list[Finding]
    pairs: list[SegmentPair]
    target_doc: Document
    summary: dict[str, int]          # counts by category & severity

def run_qa(source_path: str, target_path: str, cfg: Config) -> QaResult
#   read both -> normalize -> align -> collect alignment findings
#   run enabled SegmentChecks over each pair; run enabled DocumentChecks once
#   assign Finding.id ("F0001"...); build summary
#   if alignment returned [] pairs (strict misalignment): run only DocumentChecks that
#   don't need pairs (e.g. broken-bookmark) + keep the alignment finding
```

**Concrete test:** craft a source/target pair (3/3 aligned) with one number error + one preserved error; assert `run_qa` returns exactly 2 findings with unique ids and a correct `summary`. Separate test: 3/2 strict → result has the alignment finding and skips per-pair checks.

- [ ] Failing test → implement → pass → commit `feat: QA engine orchestration`.

**Acceptance:** engine aggregates findings, assigns ids, computes summary, honors alignment skip.

---

## SP-10 — Outputs: highlighter, HTML, CSV

**Goal:** Render `QaResult` to a highlighted `.docx` copy + HTML + CSV.

**Files:** Create `src/tqa/report/highlighter.py`, `html_report.py`, `csv_report.py`, `legend.py`; tests each.

**Logic:**
- `highlighter.py`: `def write_highlighted(target_path: str, result: QaResult, out_path: str, cfg: Config)` — open the **original** target docx (so highlight applies to real runs), and for each finding with a `snippet`, find the run(s) containing it and set `run.font.highlight_color` to the category color (`cfg.highlight_colors`). Paragraph-level findings (empty snippet) highlight the whole paragraph’s first run or are noted in report only (documented). Never edits text. Save to `out_path` (a copy).
- `html_report.py`: `def write_html(result: QaResult, out_path: str)` — Jinja2 template: summary table + legend + one row per finding (id, category, severity, segment index, source_text, target_text, message, confidence). Self-contained (inline CSS), no external/CDN assets (offline).
- `csv_report.py`: `def write_csv(result: QaResult, out_path: str)` — columns: id, category, severity, segment_index, source_text, target_text, snippet, confidence, message.
- `legend.py`: maps category → color name + human label for the report/legend.

**Concrete tests:** build a `QaResult` with 2 findings; `write_csv` → assert file has header + 2 rows with expected fields; `write_html` → assert output contains both ids and the legend and no `http`/`https` external src; `write_highlighted` on a fixture where snippet "52%" exists → reopen output docx, assert the run containing "52%" has the numbers highlight color and text is unchanged.

- [ ] Per output: failing test → implement → pass → commit.

**Acceptance:** highlighted docx is a non-destructive copy with category colors; HTML self-contained & offline; CSV complete.

---

## SP-11 — CLI wiring & end-to-end

**Goal:** Real `main.py`/`cli.py`: parse args (incl. `--alignment-mode`), load config, run engine, write all outputs.

**Files:** Rewrite `main.py` to call `src/tqa/cli.py:main`; create `cli.py`; tests `tests/test_cli_e2e.py`.

**CLI args:**
```
--source PATH (required)          # .docx | .pdf
--target PATH (required)          # .docx
--out DIR (default ./qa_out)
--config PATH                     # TOML; optional
--glossary PATH                   # optional; overrides config
--alignment-mode {strict,fuzzy}   # default strict (REQUIREMENTS CFG-8)
--disable CHECK [CHECK...]        # e.g. --disable punctuation links
--punctuation-strictness {loose,medium,strict}
--formatting-strictness {loose,medium,strict}
```
`cli.py`: build `Config` (load file, apply CLI overrides), call `run_qa`, then write `<out>/<target-stem>.highlighted.docx`, `<out>/report.html`, `<out>/report.csv`; print a one-line summary.

**Concrete test (e2e):** build a small source/target fixture with a known number error; run `main.py` via subprocess with `--source --target --out tmp`; assert exit 0, the three output files exist, and `report.csv` contains a numbers finding.

- [ ] Failing e2e test → implement → pass → commit `feat: CLI end-to-end`.

**Acceptance:** one command produces highlighted docx + HTML + CSV; `--alignment-mode fuzzy` and `--disable` work.

---

## SP-12 — Final validation, docs, packaging

**Goal:** Full suite green; README usage; dependency pin; CLAUDE.md accurate.

**Files:** Create `README.md`; finalize `pyproject.toml` pins; update `CLAUDE.md`.

- [ ] Run full `pytest -v`; record counts in `achievements.md`.
- [ ] `README.md`: install (offline), example commands, config/TOML schema, highlight legend, known limitations (PDF-source formatting is best-effort; strict punctuation is noisy; terminology Mode B is heuristic; Mode C not implemented).
- [ ] Pin dependency versions in `pyproject.toml`.
- [ ] Commit `docs: README + pinned deps + final validation`.

**Acceptance:** entire suite green; README lets a fresh user run the tool offline.

---

## Self-Review — spec coverage (REQUIREMENTS → task)

| REQUIREMENTS | Covered by |
|---|---|
| NFR-1/2 offline/confidential | No network anywhere; HTML report asset-inlined (SP-10); LLM stub local (SP-8) |
| NFR-3 core/UI separation | core in `src/tqa/`, thin CLI SP-11; GUI deferred |
| NFR-4 modular checks | `checks/*` behind protocols (SP-5..8) |
| NFR-6 config-driven toggles/strictness | `config.py` SP-1; CLI overrides SP-11 |
| INP-1..4 inputs | readers + glossary SP-2; config SP-1 |
| ALN-1..4 alignment incl. strict/fuzzy CFG-8 | SP-3; engine skip SP-9; CLI arg SP-11 |
| FR-1 numbers & signs | SP-4 extractor + SP-5 check |
| FR-2 dates | SP-4 + SP-5 |
| FR-3 preserved uppercase | SP-4 + SP-5 |
| FR-4 terminology A/B/C | SP-8 |
| FR-5 punctuation (strict default) | SP-4 map + SP-6 check |
| FR-6 formatting (medium default) | SP-7 |
| FR-7 links/jumps | SP-2 parsing + SP-6 check |
| OUT-1 highlighted docx | SP-10 highlighter |
| OUT-2 HTML+CSV report | SP-10 |
| OUT-3 summary | SP-9 summary + SP-10 |
| EH-1 misalignment | SP-3/SP-9 |
| EH-2 scanned PDF | SP-2 `ScannedPdfError` |
| EH-3/4 bad/unsupported files | SP-2 reader dispatch |
| FUT-1 LLM placeholder | SP-8 `terminology_llm.py` |
| FUT-2 GUI | out of scope; core kept UI-agnostic |

No spec requirement is left without a task.
