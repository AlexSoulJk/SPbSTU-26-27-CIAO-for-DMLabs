"""DTO для визуализатора Кода Грея ."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class Phase(str, Enum):
    IDLE = "idle"
    RUN = "run"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class GrayInput:
    n: int


@dataclass(frozen=True, slots=True)
class GraySnapshot:
    n: int
    G: tuple[int, ...]
    i: int
    p: int
    q: int
    j: int
    step: int
    phase: Phase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    n: int
    G: tuple[int, ...]
    i: int
    p: int
    step: int


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start: bool
    inp: bool
    next: bool
    reset: bool
    finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


__all__ = [
    "Phase", "GrayInput", "GraySnapshot",
    "DataPresentation", "ControlsPresentation", "StatusPresentation",
]