from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Phase(str, Enum):
    IDLE = "idle"
    RUN = "run"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class KMapInput:
    n: int


@dataclass(frozen=True, slots=True)
class Snap:
    n: int
    k: int
    r: int
    c: int
    cur_i: int | None
    cur_j: int | None
    g_i: str
    g_j: str
    val: str
    row_codes: tuple[str, ...]
    col_codes: tuple[str, ...]
    matrix: tuple[tuple[str, ...], ...]
    step: int
    phase: Phase


@dataclass(frozen=True, slots=True)
class UiData:
    n: int
    k: int
    r: int
    c: int
    cur_i: int | None
    cur_j: int | None
    g_i: str
    g_j: str
    val: str
    row_codes: tuple[str, ...]
    col_codes: tuple[str, ...]
    matrix: tuple[tuple[str, ...], ...]
    step: int


@dataclass(frozen=True, slots=True)
class UiButtons:
    start: bool
    inp: bool
    next: bool
    reset: bool
    finish: bool


@dataclass(frozen=True, slots=True)
class UiStatus:
    text: str


__all__ = [
    "KMapInput",
    "Phase",
    "Snap",
    "UiButtons",
    "UiData",
    "UiStatus",
]