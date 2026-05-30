"""Common interfaces for check modules.

Two kinds of checks:

- ``SegmentCheck`` runs once per aligned :class:`~tqa.models.SegmentPair`.
- ``DocumentCheck`` runs once over the whole document (needs cross-segment
  context, e.g. terminology self-consistency or bookmark resolution).

Both are :func:`typing.runtime_checkable` Protocols. Check modules define a
class conforming to one of them; the engine (a later task) collects and runs
them. Check modules MUST NOT register themselves here — registration is the
engine's responsibility, to keep each check independent.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from tqa.config import Config
from tqa.models import Category, Document, Finding, SegmentPair


@runtime_checkable
class SegmentCheck(Protocol):
    """A check evaluated independently on each aligned segment pair."""

    name: str
    category: Category

    def run(self, pair: SegmentPair, cfg: Config) -> list[Finding]:
        ...


@runtime_checkable
class DocumentCheck(Protocol):
    """A check evaluated once over the whole document and all pairs."""

    name: str
    category: Category

    def run(
        self,
        src: Document,
        tgt: Document,
        pairs: list[SegmentPair],
        cfg: Config,
    ) -> list[Finding]:
        ...
