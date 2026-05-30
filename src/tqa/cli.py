"""tqa.cli — Command-line interface for the EN→ZH translation QA tool.

All CLI logic lives here; main.py is kept thin as a shim.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from docx.opc.exceptions import PackageNotFoundError as _DocxNotFoundError

from tqa.config import Config
from tqa.engine import run_qa
from tqa.io.reader import ScannedPdfError, UnsupportedFileError
from tqa.report.csv_report import write_csv
from tqa.report.highlighter import write_highlighted
from tqa.report.html_report import write_html

_CHECK_NAMES = [
    "numbers",
    "dates",
    "preserved",
    "terminology",
    "punctuation",
    "formatting",
    "links",
]


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser for the tqa CLI."""
    parser = argparse.ArgumentParser(
        prog="tqa",
        description="Local, fully-offline EN-to-ZH translation quality assurance tool.",
    )
    parser.add_argument(
        "--source",
        metavar="PATH",
        required=True,
        help="Path to the English source document (.docx or .pdf).",
    )
    parser.add_argument(
        "--target",
        metavar="PATH",
        required=True,
        help="Path to the Chinese translated document (.docx).",
    )
    parser.add_argument(
        "--out",
        metavar="DIR",
        default="qa_out",
        help="Output directory for QA reports (default: qa_out).",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        default=None,
        help="Optional TOML configuration file.",
    )
    parser.add_argument(
        "--glossary",
        metavar="PATH",
        default=None,
        help="Optional glossary file; overrides config's glossary_path.",
    )
    parser.add_argument(
        "--alignment-mode",
        choices=["strict", "fuzzy"],
        default="strict",
        help="Alignment strategy: strict (1:1) or fuzzy (default: strict).",
    )
    parser.add_argument(
        "--disable",
        nargs="*",
        choices=_CHECK_NAMES,
        default=[],
        metavar="CHECK",
        help=(
            f"Disable one or more checks. Choices: {', '.join(_CHECK_NAMES)}."
        ),
    )
    parser.add_argument(
        "--punctuation-strictness",
        choices=["loose", "medium", "strict"],
        default=None,
        dest="punctuation_strictness",
        help="Strictness level for the punctuation check.",
    )
    parser.add_argument(
        "--formatting-strictness",
        choices=["loose", "medium", "strict"],
        default=None,
        dest="formatting_strictness",
        help="Strictness level for the formatting check.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the tqa CLI.

    Parameters
    ----------
    argv:
        Argument list (e.g. sys.argv[1:]). When None, argparse reads sys.argv.

    Returns
    -------
    int
        0 on success, 2 on input/IO error.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # --- Load and apply configuration overrides ---
    cfg = Config.load(args.config)
    cfg.alignment_mode = args.alignment_mode

    if args.glossary:
        cfg.glossary_path = args.glossary

    for name in (args.disable or []):
        if name in cfg.checks:
            cfg.checks[name].enabled = False

    if args.punctuation_strictness is not None:
        cfg.checks["punctuation"].strictness = args.punctuation_strictness

    if args.formatting_strictness is not None:
        cfg.checks["formatting"].strictness = args.formatting_strictness

    # --- Run QA engine ---
    try:
        result = run_qa(args.source, args.target, cfg)
    except (ScannedPdfError, UnsupportedFileError) as exc:
        print(f"tqa: unsupported or unreadable document — {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"tqa: file not found — {exc}", file=sys.stderr)
        return 2
    except _DocxNotFoundError as exc:
        print(f"tqa: document file not found — {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"tqa: I/O error — {exc}", file=sys.stderr)
        return 2

    # --- Write outputs ---
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    target_stem = Path(args.target).stem
    highlighted_path = str(out_dir / f"{target_stem}.highlighted.docx")
    html_path = str(out_dir / "report.html")
    csv_path = str(out_dir / "report.csv")

    write_highlighted(args.target, result, highlighted_path, cfg)
    write_html(result, html_path, cfg)
    write_csv(result, csv_path)

    # --- Print summary ---
    total = result.summary.get("total", 0)
    breakdown_parts = [
        f"{v} {k}"
        for k, v in result.summary.items()
        if k != "total" and k in _CHECK_NAMES
    ]
    breakdown = f" ({', '.join(breakdown_parts)})" if breakdown_parts else ""
    print(f"{total} findings{breakdown} — reports written to {out_dir}")

    return 0
