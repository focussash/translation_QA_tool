# Achievements / Progress Log

> Update this file after **every substep** (per CLAUDE.md). One subproject at a time;
> stop for user confirmation after each subproject's validation.
> Plan: `DEVELOPMENT_PLAN.md` · Spec: `../REQUIREMENTS.md`

## Status board

| Subproject | Status |
|---|---|
| SP-0  Scaffolding & environment            | ☑ done & validated |
| SP-1  Core models & config                 | ☑ done & validated |
| SP-2  Readers (docx/pdf) & glossary         | ☑ done & validated |
| SP-3  Normalization & alignment             | ☑ done & validated |
| SP-4  Shared extractors                      | ☑ done & validated |
| SP-5  Checks: numbers / dates / preserved    | ☑ done & validated |
| SP-6  Checks: punctuation / links            | ☑ done & validated |
| SP-7  Check: formatting                       | ☑ done & validated |
| SP-8  Check: terminology (A/B + C stub)      | ☑ done & validated |
| SP-9  Engine orchestration                    | ☑ done & validated |
| SP-10 Outputs: highlighter / HTML / CSV       | ☑ done & validated |
| SP-11 CLI end-to-end                          | ☑ done & validated |
| SP-12 Final validation / docs / packaging     | ☑ done & validated |

Legend: ☐ not started · ◐ in progress · ☑ done & validated

## Decisions log

- 2026-05-29 — Requirements finalized in `../REQUIREMENTS.md`.
- 2026-05-29 — Development plan written (`DEVELOPMENT_PLAN.md`).
- 2026-05-29 — Environment RESOLVED: reuse the shared `E:\MiniConda\envs\biomotum` env
  (disk-space conservation). Guard: never uninstall/upgrade existing packages; only add this
  tool's deps. `CLAUDE.md` updated accordingly.

## Work log

_(append entries here as work happens: date — what was done — test counts — deviations)_

- 2026-05-29 — **SP-0 done.** Scaffold created: `pyproject.toml` (pytest `pythonpath=["src"]`),
  `main.py` (minimal argparse), `src/tqa/` + 6 subpackages, `tests/test_smoke.py`. Installed
  missing deps into `biomotum` (python-docx, pdfplumber, openpyxl, cn2an; dateutil/jinja2/pytest
  already present) — no existing packages touched. Tests: **2 passed**. Spec review ✅; code
  review ✅ after fixing a hardcoded path in `test_smoke.py` (now `Path(__file__)`-relative).
  No commit (awaiting user).
- 2026-05-29 — **SP-1 done.** `src/tqa/models.py` (Severity, Category, RunFmt, Run, Link,
  Segment, Document, SegmentPair, Finding — exact contract) and `src/tqa/config.py` (CheckCfg,
  Config with `default()` + `load()` via stdlib tomllib). Tests: **25 passed** total
  (7 models + 16 config + 2 smoke). Spec review ✅ (exact contract match, no extra fields);
  code review ✅ (no issues — verified no mutable-default sharing, partial-TOML merge correct).
  **Wave 0 (SP-0+SP-1) complete — awaiting user commit before Wave 1.**
- 2026-05-30 — **Wave 1 (SP-2, SP-3, SP-4) done** — built in parallel by 3 subagents, disjoint dirs.
  - **SP-2** `io/`: `read_docx` (runs+fmt, internal/external hyperlinks, bookmarks), `read_pdf`
    (pdfplumber; `ScannedPdfError` on empty; PDF run-fmt intentionally not extracted — best-effort
    per REQUIREMENTS, docx is the formatting source), `read_document` dispatch, `load_glossary`
    (csv/xlsx/txt → `TermBase`). Deviation: added `--import-mode=importlib` to pyproject (tests/io
    was shadowing stdlib `io`); added **fpdf2** as a TEST-only dep (fixture generation; not imported
    by runtime code).
  - **SP-3** `align/`: `normalize` (drop blanks, reindex, no mutation), `align` (strict 1:1 /
    strict-misalign HIGH finding / fuzzy anchor-based with LOW info finding). Self-contained regex
    anchors — no `tqa.extract` import. Reviewer: Approved.
  - **SP-4** `extract/`: numbers (signs/±/ranges/cn2an), dates (EN+ZH, value-compare), preserved
    tokens, sentence split, punctuation map. **Fixed post-review:** CRITICAL `_FLOAT` regex split
    bare ≥4-digit ints (`2020`→`202,0`); date determinism (dateutil fabricated day from today →
    now `day=None` when absent); removed dead code.
  - Full suite: **166 passed.** Spec+quality reviewed (combined reviewer per subproject); 2 fix
    rounds for SP-2/SP-4 verified by direct behavioral check. **Awaiting user commit before Wave 2.**
- 2026-05-30 — **Wave 2 (SP-5..SP-8) IMPLEMENTED — formal review PENDING (session limit hit).**
  Built in parallel by 4 subagents (disjoint files). First a solo prerequisite: `checks/base.py`
  (`SegmentCheck`/`DocumentCheck` runtime_checkable Protocols) + `tests/checks/test_base.py` (3 tests).
  - **SP-5** `checks/numbers.py` (`NumbersCheck`, multiset of (value,sign,is_plus_minus)),
    `dates.py` (`DatesCheck`, DateValue set-compare), `preserved.py` (`PreservedCheck`). All SegmentChecks.
  - **SP-6** `checks/punctuation.py` (`PunctuationCheck`, SegmentCheck, loose/medium/strict, default strict),
    `links.py` (`LinksCheck`, DocumentCheck: broken-internal/dropped/altered-URL).
  - **SP-7** `checks/formatting.py` (`FormattingCheck`, SegmentCheck; offset→run mapping, anchor pinpoint
    + paragraph-level fallback, anchored suppresses paragraph dup).
  - **SP-8** `checks/terminology.py` (`TerminologyCheck`, DocumentCheck; Mode A glossary lookup,
    Mode B = repeated-source-text consistency [NOT per-word — per-word deferred to Mode C LLM],
    Mode C wired-but-inert), `llm/terminology_llm.py` (`LocalTermJudge` Protocol + `NullTermJudge` stub).
  - Full suite: **244 passed.** SP-5 added empty `tests/checks/__init__.py` (benign under importlib).
  - **NEXT SESSION (limit resets ~4:10am PT):** run spec+quality review for SP-5..SP-8 BEFORE marking
    done. FLAG for user: confirm the Mode B descope (repeated-source-text vs per-word). Then Wave 3
    (SP-9 engine → SP-10 outputs → SP-11 CLI → SP-12), solo/sequential.
- 2026-05-30 — **Wave 2 REVIEWED + FIXED + VALIDATED.** Combined spec+quality review per subproject.
  SP-5/SP-6/SP-8 approved; SP-7 had an Important gap. Fixes applied (3 parallel agents):
  - SP-5: `DatesCheck._fmt` now human-readable (`2020-01-05`/`2020-03`/`2020`); `NumbersCheck`
    extra-in-target finding now sets `target_text=raw`.
  - SP-6: removed dead `src_sentences`; hoisted `_raw_sentences_zh` out of loop; `sorted()` on
    altered-URL set iteration (determinism, NFR-5).
  - SP-7: anchor matching now compares ALL occurrences positionally (was first-occurrence only →
    missed repeated-anchor mismatches); strict==medium comment added.
  - Non-issues noted (not changed): preserved/Mode-A substring match kept (word-boundary `\b` breaks
    for ASCII tokens embedded in CJK); `25` vs `25%` not distinguished (acceptable); TerminologyCheck
    has no class-level `severity` (not required — protocols need only name/category; Finding carries severity).
  - Full suite: **250 passed.** Verified fixes by direct check. **Wave 2 complete — awaiting user
    commit + Mode B confirmation before Wave 3.**
- 2026-05-30 — User confirmed: **keep Mode B as-is**. Wave 3 started (solo/sequential).
- 2026-05-30 — **SP-9 (engine) done & validated.** `src/tqa/engine.py`: `QaResult`,
  `run_checks(src_doc,tgt_doc,cfg)`, `run_qa(paths)`; explicit `SEGMENT_CHECKS`/`DOCUMENT_CHECKS`
  assembly (no self-registration); enabled-filter; sequential `F0001…` ids; summary (total +
  per-category + per-severity); strict-misalign skips per-pair checks. Tests: **253 passed.**
  Review: Approved. Advisory (double-normalize) mitigated with a code comment (normalize is pure).
- 2026-05-30 — **SP-10 (outputs) done & validated.** `src/tqa/report/`: `legend.py`,
  `csv_report.py` (9-col CSV), `html_report.py` (self-contained, inline CSS, no external refs,
  autoescape), `highlighter.py` (opens original docx, locates snippet by TEXT SEARCH, maps span→runs,
  sets highlight_color, never mutates text, writes to a copy). Tests: **267 passed.** Review: Approved.
  Known MVP limitation: highlighter marks FIRST occurrence of a non-unique snippet (segment_index
  can't index the original file reliably due to normalization drift).
- 2026-05-30 — **SP-11 (CLI) done & validated.** `src/tqa/cli.py` (`build_parser`, `main`): flags
  --source/--target/--out/--config/--glossary/--alignment-mode/--disable/--punctuation-strictness/
  --formatting-strictness; loads config, applies overrides, runs engine, writes
  `<stem>.highlighted.docx` + `report.html` + `report.csv`, prints one-line summary; reader/file
  errors → exit 2, no traceback. `main.py` thin shim (adds src/ to path for script mode). Tests:
  **272 passed.** Review: Approved (one cosmetic nit, not fixed).
- 2026-05-30 — **SP-12 (docs/packaging/final) done & validated.** `README.md` (install/usage/all CLI
  flags/TOML schema/checks/highlight legend/glossary format/known limitations); `pyproject.toml`
  runtime deps pinned to installed versions (python-docx 1.2.0, pdfplumber 0.11.9, openpyxl 3.1.5,
  python-dateutil 2.9.0.post0, cn2an 0.5.24, jinja2 3.1.6) + `[dev]` extra (pytest 9.0.2, fpdf2 2.8.7).
- 2026-05-30 — **FINAL whole-implementation review (Opus): SHIP-READY.** Spec sweep (FR-1..7 + align
  + outputs + offline + EH) all implemented & wired; real end-to-end CLI run produced correct
  findings + 3 offline outputs; bad input → exit 2 no traceback; grep confirms zero network in
  runtime; fpdf2 dev-only; README/pins accurate. No Critical/Important. Two minor fixes applied after:
  - `DatesCheck` now excludes year-only DateValues (bare years are NumbersCheck's job) — kills a
    common false positive ("2020" EN not parsed as date vs "2020年" ZH).
  - `csv_report` writes `utf-8-sig` (BOM) so Excel on Windows shows Chinese correctly.
- 2026-05-30 — **PROJECT COMPLETE. All 12 subprojects done & validated. Full suite: 275 passed.**
  Nothing committed yet (per user's no-commit rule) — awaiting user commits on branch `feature/tqa-mvp`.
