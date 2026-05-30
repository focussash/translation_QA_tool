# Translation QA Tool — Requirements Specification

> Status: **Requirements list (NOT an implementation/development plan).**
> Once approved, a separate development plan will be derived from this document.
> Date: 2026-05-29

---

## 1. Purpose & Scope

A **local, fully offline** quality-assurance tool for **English → Chinese (EN→ZH)** translations.

Given an English source document and a Chinese target document, the tool detects suspected
translation errors and:

1. **Highlights** the suspected locations in a copy of the target Word document
   (color-coded by error category), and
2. Produces a **standalone report** listing every finding with an explanation.

The tool never modifies the original target content other than adding highlights, and it
**never connects to the network** (confidentiality is a hard requirement).

---

## 2. Definitions

| Term | Meaning |
|------|---------|
| **Source** | The English original (`.docx` or text-based `.pdf`). |
| **Target** | The Chinese translation (`.docx`). |
| **Segment / paragraph** | The unit of alignment. Source paragraph *N* corresponds to target paragraph *N*. |
| **Finding** | A single detected suspected issue, attached to a target location and a category. |
| **Anchor** | Content that appears identically in source and target (e.g. a number, symbol, or preserved uppercase string), used to locate a position inside a paragraph. |
| **Glossary / term base** | An optional user-supplied EN→ZH term list. |

---

## 3. Non-Functional Requirements & Constraints

- **NFR-1 — Offline / air-gapped.** The tool makes **zero network calls** of any kind
  (no telemetry, no update checks, no cloud LLM, no font/asset fetching). All dependencies
  are installed locally. Any future LLM integration MUST use a **local** model only.
- **NFR-2 — Confidentiality.** No document content leaves the machine. No temp files are
  uploaded anywhere. Temp files (if any) stay local and are cleaned up.
- **NFR-3 — Core / UI separation.** All checking logic lives in a **core library** that is
  callable without any UI. The first interface is a **CLI** (thin wrapper over the core).
  A **GUI** will be added later and must reuse the same core unchanged.
- **NFR-4 — Modularity.** Each check is an **independent module** exposing a common
  interface, so checks can be added/removed without touching others.
- **NFR-5 — Determinism.** With LLM disabled (the default), identical inputs produce
  identical findings.
- **NFR-6 — Configuration-driven.** Every check can be **independently enabled/disabled**
  and, where applicable, set to a **strictness level**. See §8.
- **NFR-7 — Platform.** Primary target is Windows (Python). Cross-platform is a nice-to-have,
  not a requirement.

---

## 4. Inputs

- **INP-1 — Source file:** `.docx` **or** a **text-based** `.pdf` (selectable text).
  Scanned/image PDFs are **out of scope** (no OCR); the tool must detect this and error
  clearly rather than silently producing garbage.
- **INP-2 — Target file:** `.docx`.
- **INP-3 — Optional glossary:** an EN→ZH term list (`.csv` / `.xlsx` / `.txt`). One source
  term may map to one or more acceptable target renderings. Optional.
- **INP-4 — Optional config:** a config file controlling toggles, strictness, highlight
  colors, and the punctuation equivalence map (see §8). If absent, sensible defaults apply.

---

## 5. Alignment Model

- **ALN-1** The tool assumes **strict 1:1 paragraph correspondence**: target paragraph *N*
  is the translation of source paragraph *N*.
- **ALN-2 — Normalization:** before aligning, empty paragraphs and (configurably) non-text
  paragraphs are normalized out, using consistent rules for both documents.
- **ALN-3 — Misalignment behavior (configurable).** When, after normalization, the paragraph
  counts differ (or alignment otherwise looks broken), the behavior is controlled by an
  **alignment mode** that is set via an optional argument at invocation time (CLI flag; see
  §8 CFG-8). Two modes:
  - **`strict` (default)** — the tool **does not guess**. It reports a **misalignment warning**
    identifying where counts diverge and **skips the checks that require alignment**, so the
    user can fix alignment first. Document-level checks that do not require alignment may
    still run.
  - **`fuzzy`** — the tool attempts a **best-guess fuzzy alignment** (e.g. matching segments
    by anchors such as shared numbers / preserved uppercase strings and by relative position)
    so that alignment-dependent checks can still run. Findings produced under fuzzy alignment
    are **marked as lower-confidence** in the report, and the report notes which segment pairs
    were matched heuristically.
- **ALN-4** When counts match exactly, both modes behave identically (straight 1:1).

---

## 6. Functional Requirements — Checks

Each check below specifies: **what it detects**, **how an error is decided**, default
**severity**, and (where relevant) **strictness levels**. All checks are individually
toggleable (§8).

### FR-1 — Numbers & Signs  *(severity: High)*
- Per aligned paragraph, extract all numeric values from source and target and compare them.
- Handles: integers, decimals, thousands separators (`1,000` vs `1000`), percentages,
  ranges (`3–5`, `3 to 5`), scientific notation, simple fractions, and currency amounts.
- Handles Chinese numerals (一/二/三 … 十/百/千/万, and 壹/贰/叁 …) — a Chinese-numeral value
  is compared by its numeric value.
- **Signs:** detects a missing or **reversed** sign — negative `-`, plus-minus `±` —
  between source and target.
- Flags: a numeric value present in source but missing/changed in target (or vice versa),
  and sign mismatches.

### FR-2 — Dates  *(severity: High)*
- Parse dates on both sides and compare the **actual date value** (year / month / day),
  **ignoring format differences** (e.g. `January 5, 2020` ↔ `2020年1月5日` ↔ `2020-01-05`).
- Handles date ranges.
- Flags: a date whose value differs between source and target, or a date dropped/added.

### FR-3 — Preserved Uppercase / Untranslated Strings  *(severity: Medium)*
- Identify tokens in the source that should appear **verbatim** in the target: ALL-CAPS
  tokens (length ≥ configurable min, default 2), acronyms, codes, and product names.
- Verify each such token appears **unchanged** in the corresponding target paragraph.
- Flags: a preserved string missing from, or altered in, the target.
- Configurable: minimum length, plus an optional whitelist/blacklist (e.g. ignore common
  words like `I`, `OK`).

### FR-4 — Terminology Consistency  *(severity: Medium)*
Three modes; A and B ship in v1, C is a placeholder.
- **Mode A — Glossary lookup (optional, no LLM).** For each glossary source term occurring
  in a source paragraph, check that the corresponding target paragraph contains one of the
  prescribed target renderings. Flag a missing or deviating rendering.
- **Mode B — Self-consistency (default, no LLM).** Identify source terms that recur across
  the document (heuristics: repeated capitalized phrases / repeated salient tokens), collect
  their target renderings across aligned paragraphs, and flag a term that is **rendered
  inconsistently** (more than one distinct translation) across the document. This is
  best-effort, since locating the target rendering is heuristic.
- **Mode C — Semantic plausibility (placeholder / future, local LLM).** With no glossary,
  judge whether a target rendering is a plausible translation of a source term. **A clean
  plug-in interface is defined now; the implementation is deferred** (stub only). Must remain
  fully offline (local model) if implemented.

### FR-5 — Punctuation  *(severity: Low/Info; default strictness: **Strict**)*
Uses an editable **EN→ZH punctuation equivalence map** (e.g. `.`→`。`, `,`→`，`, `;`→`；`,
`:`→`：`, `?`→`？`, `!`→`！`, `()`→`（）`, `""`→`""`/`「」`, `—`→`——`, `...`→`……`).
- **Loose:** paired-symbol balance (brackets/quotes balanced) in the target; and detection of
  **half-width** punctuation embedded inside Chinese text where full-width is expected.
- **Medium:** Loose **+** per-sentence **terminal punctuation presence** (a source sentence
  ending in `.`/`?`/`!` should have a corresponding `。`/`？`/`！` in the matched target sentence)
  **+** full/half-width usage consistency.
- **Strict (default per requirement):** Medium **+** per-sentence punctuation **correspondence**
  using the equivalence map — each source punctuation mark should have a counterpart in the
  target sentence and vice versa; mismatches are flagged.
  *Note: strict mode is intentionally aggressive and is expected to produce more
  false positives, since EN→ZH legitimately remaps punctuation; this trade-off is accepted.*

### FR-6 — Formatting (super/subscript, bold, italic, underline)  *(severity: Medium; default strictness: **Medium**)*
Difficulty: because the text differs, character-by-character alignment is not possible.
- **Loose (paragraph-level presence):** for each aligned paragraph, compare the **set of
  formats used**. If the source paragraph uses a format (e.g. superscript) and the target
  paragraph does not (or vice versa), flag at the **paragraph level** ("formatting possibly
  lost in this paragraph"), without pinpointing the exact character.
- **Medium (anchor-based, default):** Loose **+** use **anchors** (numbers, symbols,
  preserved uppercase strings, formula fragments such as the `2` in `CO₂` or `x²`, `m³`) that
  appear in both source and target to **pinpoint** and verify that the anchored content
  carries the **same formatting** on both sides. When no anchor can be located, fall back to
  the paragraph-level presence check.
- **Strict (full span mapping):** attempt to map every formatted run to its translation —
  this requires reliable word-level alignment (not available) and produces many false
  positives; **not recommended / not default**.

### FR-7 — Internal Jump Links & Hyperlinks  *(severity: High for broken links)*
- **Internal jumps:** for hyperlinks / cross-references / TOC field links / bookmarks in the
  target that point to an internal anchor, verify the **anchor exists** (link not broken).
- **Presence vs source:** compare the count/structure of links between matched source and
  target segments; flag links that were dropped or added.
- **External hyperlinks:** verify the **URL is unchanged** between matched source and target
  segments (a translator accidentally altering a URL is an error).
- Flags: broken internal jumps, dropped/added links, and altered URLs.

---

## 7. Outputs

- **OUT-1 — Highlighted target `.docx`.** A **copy** of the target document with suspected
  locations highlighted. Highlights are **color-coded by category** (e.g. numbers = yellow,
  terminology = green, …) and accompanied by a **legend** (e.g. on a cover page or in the
  report). The original target file is never overwritten; original content (other than
  highlight marks) is unchanged.
- **OUT-2 — Standalone report.** A self-contained **HTML** report (primary) and a **CSV**
  export. Each finding includes: finding ID, **location** (paragraph index and, where
  available, the anchor/snippet), category, severity, **source text**, **target text**, and a
  human-readable **explanation** of the suspected problem.
- **OUT-3 — Summary.** Totals by category and severity, plus any misalignment / skipped-check
  warnings (§5, §9).

---

## 8. Configuration

A single config controls behavior; defaults apply when absent.
- **CFG-1** Per-check enable/disable (FR-1 … FR-7).
- **CFG-2** Per-check strictness where applicable (default: punctuation = Strict,
  formatting = Medium).
- **CFG-3** Highlight color map (category → color) and severity overrides.
- **CFG-4** Glossary file path (enables Mode A) and terminology options.
- **CFG-5** Preserved-string options (min length, whitelist/blacklist).
- **CFG-6** Editable EN→ZH punctuation equivalence map (used by FR-5).
- **CFG-7** Paragraph normalization rules (FR ALN-2).
- **CFG-8** Alignment mode (`strict` | `fuzzy`, default `strict`), exposed as an optional
  CLI argument at invocation time (and via config). Controls §5 ALN-3 behavior.

---

## 9. Error Handling

The tool must fail clearly and locally for:
- **EH-1** Misaligned documents (paragraph counts differ) → misalignment warning, skip
  alignment-dependent checks (§5).
- **EH-2** Scanned / image-only PDF (no extractable text) → clear error, no OCR attempted.
- **EH-3** Unreadable / corrupt / password-protected files → clear error.
- **EH-4** Unsupported file type → clear error.

---

## 10. Out of Scope (v1)

- OCR / scanned-PDF support.
- Translation directions other than EN→ZH.
- Auto-correcting / editing the translation (the tool flags, it does not fix).
- Cloud / online LLMs of any kind.
- Bilingual single-file formats (e.g. TMX, two-column tables) — source and target are
  separate files.
- Source/target formats other than {`.docx`, text `.pdf`} → {`.docx`}.

---

## 11. Future / Placeholders

- **FUT-1** Local-LLM semantic terminology check (FR-4 Mode C) — interface now, implementation later.
- **FUT-2** GUI front-end reusing the core (NFR-3).

---

## 12. Open Assumptions (please confirm during review)

- **ASM-1** "Strict 1:1 paragraph correspondence" is the common case. When it does not hold,
  the alignment mode (§5 ALN-3, CFG-8) decides the behavior: `strict` (default) warns + skips
  alignment-dependent checks; `fuzzy` (opt-in via CLI argument) attempts best-guess alignment
  with lower-confidence findings.
- **ASM-2** Highlight-only on the document (no Word comments) is acceptable, because the
  standalone report (OUT-2) carries the detailed explanations.
- **ASM-3** A single report in HTML + CSV is sufficient (no PDF report needed in v1).
