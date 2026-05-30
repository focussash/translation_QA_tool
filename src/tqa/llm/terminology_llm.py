"""tqa.llm.terminology_llm — Local-LLM placeholder for term plausibility.

Mode C of the terminology check. The :class:`LocalTermJudge` Protocol defines
the shape a local model would conform to; :class:`NullTermJudge` is the inert
default used everywhere by default — it has no model and no network access and
approves everything, keeping the terminology check fully deterministic and
LLM-free unless a real judge is wired in later.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LocalTermJudge(Protocol):
    """Structural interface for a local term-rendering plausibility judge."""

    def is_plausible(self, en: str, zh: str) -> bool:
        ...


class NullTermJudge:
    """Inert default (no model, no network). Approves everything."""

    def is_plausible(self, en: str, zh: str) -> bool:
        return True
