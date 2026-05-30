"""tqa.config — Configuration dataclasses and loading logic.

Config.default() produces the canonical defaults used when no config file
is present. Config.load(path) reads a TOML file and merges it on top of
the defaults, so only keys present in the TOML are overridden.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CheckCfg:
    enabled: bool = True
    strictness: str = "medium"  # only meaningful for punctuation/formatting


@dataclass
class Config:
    checks: dict[str, CheckCfg]     # keyed by check name
    alignment_mode: str = "strict"  # "strict" | "fuzzy"
    glossary_path: str | None = None
    preserved_min_len: int = 2
    preserved_whitelist: frozenset[str] = field(default_factory=lambda: frozenset({"I", "A", "OK"}))
    highlight_colors: dict[str, str] = field(default_factory=dict)  # category.value -> WD_COLOR_INDEX name
    punctuation_map: dict[str, str] = field(default_factory=dict)   # EN -> ZH; empty = "use built-in" (later task)

    @classmethod
    def default(cls) -> "Config":
        """Return the canonical default configuration."""
        checks: dict[str, CheckCfg] = {
            "numbers":     CheckCfg(enabled=True, strictness="medium"),
            "dates":       CheckCfg(enabled=True, strictness="medium"),
            "preserved":   CheckCfg(enabled=True, strictness="medium"),
            "terminology": CheckCfg(enabled=True, strictness="medium"),
            "punctuation": CheckCfg(enabled=True, strictness="strict"),
            "formatting":  CheckCfg(enabled=True, strictness="medium"),
            "links":       CheckCfg(enabled=True, strictness="medium"),
        }
        highlight_colors: dict[str, str] = {
            "numbers":     "YELLOW",
            "dates":       "TURQUOISE",
            "preserved":   "PINK",
            "terminology": "BRIGHT_GREEN",
            "punctuation": "GRAY_25",
            "formatting":  "VIOLET",
            "links":       "RED",
            "alignment":   "DARK_YELLOW",
        }
        return cls(
            checks=checks,
            alignment_mode="strict",
            glossary_path=None,
            preserved_min_len=2,
            preserved_whitelist=frozenset({"I", "A", "OK"}),
            highlight_colors=highlight_colors,
            punctuation_map={},
        )

    @classmethod
    def load(cls, path: str | None) -> "Config":
        """Load config from a TOML file, falling back to defaults.

        If *path* is None or the file does not exist, returns Config.default().
        Otherwise starts from defaults and overrides only keys present in the
        TOML.  Supported top-level scalar fields: alignment_mode,
        glossary_path, preserved_min_len.  Per-check overrides are expressed
        as ``[checks.<name>]`` tables with optional ``enabled`` and
        ``strictness`` keys.
        """
        if path is None:
            return cls.default()

        toml_path = Path(path)
        if not toml_path.exists():
            return cls.default()

        with toml_path.open("rb") as fh:
            data = tomllib.load(fh)

        cfg = cls.default()

        # Override top-level scalar fields when present in TOML
        if "alignment_mode" in data:
            cfg.alignment_mode = data["alignment_mode"]
        if "glossary_path" in data:
            cfg.glossary_path = data["glossary_path"]
        if "preserved_min_len" in data:
            cfg.preserved_min_len = data["preserved_min_len"]

        # Override per-check settings: [checks.<name>] tables
        checks_table: dict[str, dict] = data.get("checks", {})
        for check_name, overrides in checks_table.items():
            if check_name not in cfg.checks:
                # Unknown check name — create with defaults and apply overrides
                cfg.checks[check_name] = CheckCfg()
            check_cfg = cfg.checks[check_name]
            if "enabled" in overrides:
                check_cfg.enabled = overrides["enabled"]
            if "strictness" in overrides:
                check_cfg.strictness = overrides["strictness"]

        return cfg
