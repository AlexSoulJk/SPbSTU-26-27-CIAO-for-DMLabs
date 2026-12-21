"""DTO для визуализатора Окучивания (MakeHeap)."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class Phase(str, Enum):
    IDLE = "idle"
    RUN = "run"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class HeapInput:
    values: tuple[int, ...]
    mode: str  # "step" или "auto"


@dataclass(frozen=True, slots=True)
class HeapSnapshot:
    values: tuple[int, ...]
    i: int
    l: int
    r: int
    m: int
    swapped: bool
    ticks: int
    phase: Phase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    values: tuple[int, ...]
    i: int
    l: int
    r: int
    m: int
    swapped: bool
    ticks: int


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


def parse_values(text: str) -> tuple[int, ...] | None:
    """Разбирает строку в массив целых чисел. Возвращает None при ошибке."""
    parts = text.replace(",", " ").split()
    if not parts:
        return None
    try:
        return tuple(int(p) for p in parts)
    except ValueError:
        return None