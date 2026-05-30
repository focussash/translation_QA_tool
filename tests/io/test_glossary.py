"""Tests for tqa.io.glossary."""
from __future__ import annotations

from pathlib import Path

import pytest

from tqa.io.glossary import load_glossary, TermBase

FIXTURES = Path(__file__).parent.parent / "fixtures"
GLOSSARY_CSV = FIXTURES / "glossary.csv"
GLOSSARY_XLSX = FIXTURES / "glossary.xlsx"
GLOSSARY_TXT = FIXTURES / "glossary.txt"


@pytest.fixture(scope="module", autouse=True)
def ensure_fixtures():
    """Build glossary fixtures if missing."""
    needed = [GLOSSARY_CSV, GLOSSARY_XLSX, GLOSSARY_TXT]
    if not all(p.exists() for p in needed):
        import sys
        sys.path.insert(0, str(FIXTURES.parent))
        from fixtures.build_fixtures import build_glossary_csv, build_glossary_xlsx, build_glossary_txt
        if not GLOSSARY_CSV.exists():
            build_glossary_csv()
        if not GLOSSARY_XLSX.exists():
            build_glossary_xlsx()
        if not GLOSSARY_TXT.exists():
            build_glossary_txt()


class TestTermBase:
    def test_termbase_is_dataclass(self):
        tb = TermBase(entries=[])
        assert isinstance(tb, TermBase)

    def test_termbase_entries_type(self):
        tb = TermBase(entries=[("server", frozenset({"服务器"}))])
        assert isinstance(tb.entries, list)
        assert isinstance(tb.entries[0][0], str)
        assert isinstance(tb.entries[0][1], frozenset)


class TestLoadGlossaryCSV:
    @pytest.fixture(scope="class")
    def tb(self):
        return load_glossary(str(GLOSSARY_CSV))

    def test_returns_termbase(self, tb):
        assert isinstance(tb, TermBase)

    def test_has_entries(self, tb):
        assert len(tb.entries) > 0

    def test_server_entry_present(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert "server" in entry_map, f"'server' not in {list(entry_map.keys())}"

    def test_server_has_both_zh_renderings(self, tb):
        """server should have both 服务器 and 伺服器 (two rows in CSV)."""
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        zh_set = entry_map["server"]
        assert "服务器" in zh_set, f"服务器 not in {zh_set}"
        assert "伺服器" in zh_set, f"伺服器 not in {zh_set}"

    def test_zh_set_is_frozenset(self, tb):
        for _en, zh_set in tb.entries:
            assert isinstance(zh_set, frozenset)

    def test_other_entries_present(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert "client" in entry_map
        assert "network" in entry_map

    def test_client_has_one_rendering(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert entry_map["client"] == frozenset({"客户端"})


class TestLoadGlossaryXLSX:
    @pytest.fixture(scope="class")
    def tb(self):
        return load_glossary(str(GLOSSARY_XLSX))

    def test_returns_termbase(self, tb):
        assert isinstance(tb, TermBase)

    def test_server_has_both_zh_renderings(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert "server" in entry_map
        zh_set = entry_map["server"]
        assert "服务器" in zh_set
        assert "伺服器" in zh_set

    def test_other_entries_present(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert "client" in entry_map
        assert "network" in entry_map


class TestLoadGlossaryTXT:
    @pytest.fixture(scope="class")
    def tb(self):
        return load_glossary(str(GLOSSARY_TXT))

    def test_returns_termbase(self, tb):
        assert isinstance(tb, TermBase)

    def test_server_has_both_zh_renderings(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert "server" in entry_map
        zh_set = entry_map["server"]
        assert "服务器" in zh_set
        assert "伺服器" in zh_set

    def test_other_entries_present(self, tb):
        entry_map = {en: zh_set for en, zh_set in tb.entries}
        assert "client" in entry_map
        assert "network" in entry_map


class TestLoadGlossaryUnsupported:
    def test_unsupported_extension_raises(self):
        with pytest.raises(ValueError, match="[Uu]nsupported"):
            load_glossary("glossary.json")
