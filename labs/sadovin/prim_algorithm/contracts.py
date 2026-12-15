from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    C: list[list[float]]


@dataclass(frozen=True, slots=True)
class Snapshot:
    i: int
    S: set[int]
    T: set[tuple[int, int]]
    a: list[int]
    b: list[float]
    ticks: int


__all__ = ["Snapshot", "StartInput"]
