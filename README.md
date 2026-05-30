# tqa — EN→ZH Translation QA Tool

`tqa` is a **local, fully-offline** quality-assurance tool for English-to-Chinese (EN→ZH)
translations. It accepts an English source document and a Chinese target document, runs seven
categories of checks, then produces:

- a color-highlighted copy of the target `.docx` (issues marked by category),
- a standalone `report.html`, and
- a `report.csv` export.

Zero network calls are made at any point during a run. All dependencies are installed locally;
document content never leaves the machine.

---

## Requirements

- Python 3.13+
- Conda environment (or any venv). The instructions below use the project's Conda env at
  `E:\MiniConda\envs\biomotum`.

---

## Install

Installing dependencies requires network access **once**. After that the tool runs entirely
offline.

```powershell
# Install runtime dependencies into the Conda env
"E:\MiniConda\envs\biomotum\python.exe" -m pip install `
    "python-docx==1.2.0" `
    "pdfplumber==0.11.9" `
    "openpyxl==3.1.5" `
    "python-dateutil==2.9.0.post0" `
    "cn2an==0.5.24" `
    "jinja2==3.1.6"

# Install the tqa package itself (editable)
"E:\MiniConda\envs\biomotum\python.exe" -m pip install -e .

# Also install test/dev tools (optional)
"E:\MiniConda\envs\biomotum\python.exe" -m pip install -e ".[dev]"
```

---

## Usage

```
tqa --source PATH --target PATH [options]
```

### Required arguments

| Flag | Description |
|------|-------------|
| `--source PATH` | English source document (`.docx` or text-based `.pdf`). |
| `--target PATH` | Chinese translated document (`.docx`). |

### Optional arguments

| Flag | Default | Description |
|------|---------|-------------|
| `--out DIR` | `qa_out` | Output directory for all reports. |
| `--config PATH` | *(none)* | TOML configuration file. |
| `--glossary PATH` | *(none)* | Glossary file (`.csv` / `.xlsx` / `.txt`); overrides `glossary_path` in the config. |
| `--alignment-mode {strict,fuzzy}` | `strict` | Alignment strategy: `strict` = 1:1, error on count mismatch; `fuzzy` = best-guess with lower-confidence flag. |
| `--disable [CHECK ...]` | *(none)* | Disable one or more checks. Choices: `numbers dates preserved terminology punctuation formatting links`. |
| `--punctuation-strictness {loose,medium,strict}` | *(config default: strict)* | Strictness for the punctuation check. |
| `--formatting-strictness {loose,medium,strict}` | *(config default: medium)* | Strictness for the formatting check. |

### Output files

All three files are written to `--out` (default `qa_out/`):

| File | Description |
|------|-------------|
| `<target-stem>.highlighted.docx` | Copy of the target document with color-coded highlights. |
| `report.html` | Standalone HTML report listing every finding. |
| `report.csv` | CSV export of all findings. |

### Example commands

```powershell
# Minimal: strict 1:1 alignment, all checks on, no glossary
"E:\MiniConda\envs\biomotum\python.exe" -m tqa `
    --source doc\en_original.docx `
    --target doc\zh_translation.docx

# With glossary, custom output dir, and loose punctuation
"E:\MiniConda\envs\biomotum\python.exe" -m tqa `
    --source doc\en_original.docx `
    --target doc\zh_translation.docx `
    --glossary terms\glossary.csv `
    --out results\ `
    --punctuation-strictness loose

# Fuzzy alignment, disable formatting and links checks
"E:\MiniConda\envs\biomotum\python.exe" -m tqa `
    --source doc\en_original.pdf `
    --target doc\zh_translation.docx `
    --alignment-mode fuzzy `
    --disable formatting links
```

---

## Configuration (TOML)

Pass `--config my_config.toml` to override defaults. Only keys present in the file are
applied; everything else stays at its default.

### Supported top-level keys

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `alignment_mode` | string | `"strict"` | `"strict"` or `"fuzzy"`. |
| `glossary_path` | string | *(none)* | Path to glossary file. |
| `preserved_min_len` | integer | `2` | Minimum character length for an ALL-CAPS token to be treated as preserved. |

### Per-check tables: `[checks.<name>]`

Each of the seven check names (`numbers`, `dates`, `preserved`, `terminology`,
`punctuation`, `formatting`, `links`) accepts:

| Key | Type | Description |
|-----|------|-------------|
| `enabled` | bool | `true` to run the check, `false` to skip it. |
| `strictness` | string | `"loose"`, `"medium"`, or `"strict"`. Only meaningful for `punctuation` and `formatting`. |

### Example TOML

```toml
alignment_mode = "fuzzy"
glossary_path  = "terms/glossary.csv"
preserved_min_len = 3

[checks.punctuation]
strictness = "medium"

[checks.formatting]
strictness = "loose"

[checks.links]
enabled = false
```

---

## Checks

| # | Name | Default severity | Default strictness | Notes |
|---|------|------------------|--------------------|-------|
| 1 | **numbers** | High | medium | Numeric values, signs (−/±), Chinese numerals. |
| 2 | **dates** | High | medium | Date value comparison across EN/ZH formats. |
| 3 | **preserved** | Medium | medium | ALL-CAPS tokens / acronyms that must appear verbatim. |
| 4 | **terminology** | Medium | medium | Glossary lookup (Mode A) or cross-document consistency (Mode B). |
| 5 | **punctuation** | Low/Info | **strict** | EN→ZH punctuation equivalence; full/half-width usage. |
| 6 | **formatting** | Medium | medium | Bold, italic, superscript, underline via anchor matching. |
| 7 | **links** | High | medium | Broken internal jumps, dropped/added links, altered URLs. |

---

## Highlight legend

Each category maps to a distinct highlight color in `<target-stem>.highlighted.docx`:

| Category | Color |
|----------|-------|
| numbers | Yellow |
| dates | Turquoise |
| preserved | Pink |
| terminology | Bright Green |
| punctuation | Gray 25% |
| formatting | Violet |
| links | Red |
| alignment | Dark Yellow |

---

## Glossary format

Supply a glossary with `--glossary` (or `glossary_path` in config). Supported formats:
`.csv`, `.xlsx`, `.txt`.

- **CSV / XLSX:** must have (at minimum) columns `en` and `zh`. One row per term. A single
  source term may appear on multiple rows with different `zh` values — all listed translations
  are accepted as correct.
- **TXT:** one `en\tzh` tab-separated pair per line.

Example CSV:

```csv
en,zh
Machine Learning,机器学习
Machine Learning,机器学习技术
API,API
```

---

## Known limitations

- **PDF source formatting not extracted.** When the source is a `.pdf`, paragraph text is
  extracted on a best-effort basis, but no formatting metadata (bold, italic, etc.) is
  available from PDFs. Formatting checks will produce no findings for PDF sources. Use
  `.docx` as the source if formatting checks matter.

- **Strict punctuation is intentionally noisy.** The default `strict` punctuation mode
  performs per-sentence punctuation correspondence and is expected to produce false positives,
  because EN→ZH translation legitimately remaps punctuation in many cases. Use
  `--punctuation-strictness medium` or `loose` to reduce noise.

- **Terminology Mode B is consistency-only.** When no glossary is provided, the terminology
  check (Mode B) detects source terms that are translated inconsistently across the document
  — it does **not** evaluate whether any individual translation is semantically correct.

- **Terminology Mode C is not implemented.** The LLM-based semantic plausibility check
  (Mode C) exists only as a stub (`NullTermJudge`). No actual judgment is performed. This
  placeholder is reserved for a future local-model integration.

- **Highlighter marks first occurrence only.** When a snippet that triggered a finding is
  not unique within a paragraph, the highlighter marks the first occurrence of that text.

- **Alignment assumes 1:1 paragraphs.** The tool aligns source paragraph N to target
  paragraph N after normalizing empty paragraphs. If the paragraph count differs, `strict`
  mode (the default) reports a misalignment warning and skips alignment-dependent checks.
  Use `--alignment-mode fuzzy` when the documents have unequal paragraph counts; findings
  produced under fuzzy alignment are marked as lower-confidence.
