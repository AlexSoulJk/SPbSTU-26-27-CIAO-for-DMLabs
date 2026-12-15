from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    n: int


@dataclass(frozen=True, slots=True)
class Snapshot:
    i: int
    j: int
    val: list[bool]
    M: list[list[list[bool]]]
    ticks: int


__all__ = ["Snapshot", "StartInput"]
