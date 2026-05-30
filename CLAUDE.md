# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Important**: Always check the `claude-memory/` folder for project context, plans, and progress tracking before starting any work.

## Development Guidelines

- **Follow the plan**: Always refer to `DEVELOPMENT_PLAN.md` before writing any code. The plan defines the implementation order and specifications.
- **Plan changes require approval**: Even with auto-accept enabled, **you MUST ask the user for explicit permission** before modifying DEVELOPMENT_PLAN.md. Never silently iterate on the plan.
- **Modularity is mandatory**: Avoid monolith code at all costs. Split functionality into small, focused modules. Each file should have a single responsibility.

### Progress Tracking (CRITICAL)

- **After EVERY substep**: Update `achievements.md` immediately with what was accomplished. Do not wait until a full subproject is complete.
- **Re-read claude-memory/ after every step**: Before starting any new work, re-read `DEVELOPMENT_PLAN.md` and `achievements.md` to ensure you are still aligned with the plan and aware of current progress.
- **Parallel execution allowed (no error cascade)**: Independent subprojects MAY be implemented concurrently by separate subagents, but ONLY when **(a)** all of their dependencies are already implemented **and validated**, and **(b)** they touch **disjoint files** (no shared file is edited by two agents at once). Foundation and integration subprojects (scaffolding, core models/contracts, engine, CLI) run **solo/sequentially** because everything else depends on them. Group work into "waves"; **validate the whole wave before starting the next.** A bug in one parallel sibling must never block or corrupt another — if two subprojects could affect each other, they are NOT in the same wave.
- **Checkpoint between waves**: After a wave passes validation, **stop and hand off to the user** to commit (and optionally review) before the next wave begins.
- **Validation before proceeding**: After implementing a subproject, run tests and show results to the user. Do not proceed until validation passes.
- **Document everything**: Include test counts, file changes, any deviations from the plan (e.g., using `cnlunar` instead of `sxtwl`), and any issues encountered.

## Project Overview

A **local, fully-offline EN→ZH translation QA tool**. Given an English source (`.docx` or
text-based `.pdf`) and a Chinese target (`.docx`), it detects suspected translation errors —
numbers/signs, dates, preserved uppercase strings, terminology consistency, punctuation,
formatting (super/subscript/bold/italic/underline), and internal/jump links — then outputs a
**highlighted copy** of the target `.docx` plus a standalone **HTML/CSV report**.

**Hard constraint:** the tool makes **zero network calls** (confidentiality). Any future LLM
must be a local model.

- Spec (what to build): `REQUIREMENTS.md`
- Plan (how/order): `claude-memory/DEVELOPMENT_PLAN.md`
- Progress: `claude-memory/achievements.md`

## Environment

**CRITICAL**: This project uses a MiniConda virtual environment. **NEVER** install packages into native Python.

```
Virtual env: E:\MiniConda\envs\biomotum
Python:      3.13.1
```

> **Shared environment**: `biomotum` is shared with an unrelated project. **Do NOT uninstall,
> upgrade, or downgrade existing packages** — only `pip install` the additions this project
> needs. The deps below are pure-Python and small.

All commands MUST use the full venv Python path:
```bash
# Run the application
"E:\MiniConda\envs\biomotum\python.exe" main.py --source <src.docx|src.pdf> --target <tgt.docx> --out <outdir>

# Install dependencies (INTO VENV ONLY)
"E:\MiniConda\envs\biomotum\python.exe" -m pip install <package>

# Run tests
"E:\MiniConda\envs\biomotum\python.exe" -m pytest tests/ -v
```

**This project's dependencies**: python-docx, pdfplumber, openpyxl, python-dateutil, cn2an, jinja2, pytest
**Pre-existing in the shared env (unrelated — leave alone)**: pygame, cnlunar, moderngl, pyrr, numpy

## Permissions

- **Bash**: You may run ALL bash commands freely (dangerously skip permissions) **UNLESS** you are deleting files/folders or installing non-Python things. Tests, pip installs into the shared venv, running the app, and non-committing git commands are all fine without asking.
- **Git — NEVER commit**: You (and any subagent) may run any **non-committing** git command freely — `branch`, `worktree`, `checkout`, `switch`, `status`, `diff`, `log`, `add`, `stash`. **You MUST NOT create commits or anything that creates one: no `git commit`, `git merge`, `git rebase`, `git cherry-pick`, `git push`.** The user makes **ALL** commits personally. When work is validated, **stop and tell the user exactly what to commit.**
- **File edits**: Proceed freely for implementation work.

## Architecture

- **Core library `src/tqa/` is UI-agnostic**: read → align → independent check modules →
  findings → outputs. The CLI (`main.py` + `src/tqa/cli.py`) is a thin wrapper; a future GUI
  reuses the same core unchanged.
- **Each check is an isolated module** (`src/tqa/checks/`: numbers, dates, preserved,
  terminology, punctuation, formatting, links) behind the `SegmentCheck` / `DocumentCheck`
  protocols in `src/tqa/checks/base.py`.
- **Data-model contracts** (`src/tqa/models.py`) and the **full file structure** are defined in
  `claude-memory/DEVELOPMENT_PLAN.md` — consult it before adding modules.
