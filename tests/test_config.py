# tests/test_config.py
"""Tests for tqa.config (SP-1)."""
import pytest

from tqa.config import CheckCfg, Config
from tqa.models import Category


EXPECTED_CHECK_KEYS = {"numbers", "dates", "preserved", "terminology", "punctuation", "formatting", "links"}
EXPECTED_HIGHLIGHT_KEYS = {c.value for c in Category}  # all 8 category values


# ---------------------------------------------------------------------------
# Config.default()
# ---------------------------------------------------------------------------

def test_default_has_all_seven_checks():
    cfg = Config.default()
    assert set(cfg.checks.keys()) == EXPECTED_CHECK_KEYS


def test_default_all_checks_enabled():
    cfg = Config.default()
    for name, check in cfg.checks.items():
        assert check.enabled is True, f"Check '{name}' should be enabled by default"


def test_default_punctuation_strictness_strict():
    cfg = Config.default()
    assert cfg.checks["punctuation"].strictness == "strict"


def test_default_formatting_strictness_medium():
    cfg = Config.default()
    assert cfg.checks["formatting"].strictness == "medium"


def test_default_other_checks_strictness_medium():
    cfg = Config.default()
    for name in EXPECTED_CHECK_KEYS - {"punctuation", "formatting"}:
        assert cfg.checks[name].strictness == "medium", f"Check '{name}' strictness should be 'medium'"


def test_default_alignment_mode():
    cfg = Config.default()
    assert cfg.alignment_mode == "strict"


def test_default_glossary_path_none():
    cfg = Config.default()
    assert cfg.glossary_path is None


def test_default_preserved_min_len():
    cfg = Config.default()
    assert cfg.preserved_min_len == 2


def test_default_highlight_colors_has_all_category_keys():
    cfg = Config.default()
    assert set(cfg.highlight_colors.keys()) == EXPECTED_HIGHLIGHT_KEYS


def test_default_highlight_colors_exact_values():
    cfg = Config.default()
    expected = {
        "numbers": "YELLOW",
        "dates": "TURQUOISE",
        "preserved": "PINK",
        "terminology": "BRIGHT_GREEN",
        "punctuation": "GRAY_25",
        "formatting": "VIOLET",
        "links": "RED",
        "alignment": "DARK_YELLOW",
    }
    assert cfg.highlight_colors == expected


def test_default_punctuation_map_empty():
    cfg = Config.default()
    assert cfg.punctuation_map == {}


# ---------------------------------------------------------------------------
# Config.load(None)
# ---------------------------------------------------------------------------

def test_load_none_equals_default():
    cfg = Config.load(None)
    default = Config.default()
    assert cfg.alignment_mode == default.alignment_mode
    assert cfg.glossary_path == default.glossary_path
    assert cfg.preserved_min_len == default.preserved_min_len
    assert set(cfg.checks.keys()) == set(default.checks.keys())


def test_load_none_alignment_mode_strict():
    cfg = Config.load(None)
    assert cfg.alignment_mode == "strict"


# ---------------------------------------------------------------------------
# Config.load(path) — TOML overrides
# ---------------------------------------------------------------------------

def test_load_toml_overrides(tmp_path):
    toml_content = (
        'alignment_mode = "fuzzy"\n'
        "[checks.links]\n"
        "enabled = false\n"
    )
    p = tmp_path / "test_config.toml"
    p.write_text(toml_content, encoding="utf-8")

    cfg = Config.load(str(p))

    # Overridden fields
    assert cfg.alignment_mode == "fuzzy"
    assert cfg.checks["links"].enabled is False

    # Unspecified checks still default
    assert cfg.checks["numbers"].enabled is True
    assert cfg.checks["punctuation"].strictness == "strict"


def test_load_toml_missing_file_returns_default(tmp_path):
    missing = tmp_path / "nonexistent.toml"
    cfg = Config.load(str(missing))
    assert cfg.alignment_mode == "strict"


def test_load_toml_full_override(tmp_path):
    toml_content = (
        'alignment_mode = "fuzzy"\n'
        'glossary_path = "C:/terms.csv"\n'
        "preserved_min_len = 3\n"
        "[checks.punctuation]\n"
        'strictness = "medium"\n'
    )
    p = tmp_path / "full.toml"
    p.write_text(toml_content, encoding="utf-8")

    cfg = Config.load(str(p))

    assert cfg.alignment_mode == "fuzzy"
    assert cfg.glossary_path == "C:/terms.csv"
    assert cfg.preserved_min_len == 3
    assert cfg.checks["punctuation"].strictness == "medium"
    # Everything else untouched
    assert cfg.checks["links"].enabled is True
    assert cfg.highlight_colors["numbers"] == "YELLOW"
