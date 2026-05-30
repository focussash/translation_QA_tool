"""Tests for the check protocols in tqa.checks.base."""
from tqa.checks.base import DocumentCheck, SegmentCheck
from tqa.config import Config
from tqa.models import Category, Document, Finding, SegmentPair


class _GoodSegmentCheck:
    name = "good"
    category = Category.NUMBERS

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        return []


class _GoodDocumentCheck:
    name = "good_doc"
    category = Category.LINKS

    def run(self, src: Document, tgt: Document,
            pairs: list[SegmentPair], cfg: Config) -> list[Finding]:
        return []


class _NotACheck:
    name = "bad"
    category = Category.NUMBERS
    # no run method


def test_conforming_segment_check_is_recognized():
    assert isinstance(_GoodSegmentCheck(), SegmentCheck)


def test_conforming_document_check_is_recognized():
    assert isinstance(_GoodDocumentCheck(), DocumentCheck)


def test_missing_run_is_not_a_check():
    assert not isinstance(_NotACheck(), SegmentCheck)
    assert not isinstance(_NotACheck(), DocumentCheck)
