from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartInput:
    P: list[float]


@dataclass(frozen=True, slots=True)
class SnapshotDraw:
    k: int
    b: int
    e: int
    m: int
    P: list[float]
    C: list[list[bool | None]]
    ell: list[int]
    ticks: int

@dataclass(frozen=True, slots=True)
class SnapshotMed:
    b: int
    e: int
    P: list[float]


__all__ = ["SnapshotMed", "SnapshotDraw", "StartInput"]
