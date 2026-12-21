"""DTO для визуализатора Карты Карно (код Грея)."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class Phase(str, Enum):
    IDLE = "idle"
    RUN = "run"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class KarnaughInput:
    n: int
    mode: str  # "step" или "auto"


@dataclass(frozen=True, slots=True)
class KarnaughSnapshot:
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
    ticks: int
    phase: Phase


@dataclass(frozen=True, slots=True)
class DataPresentation:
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


def validate_n(n: int) -> str | None:
    if n < 1 or n > 6:
        return f"Ошибка: n должно быть от 1 до 6 (получено {n})."
    return None


def gray_code(x: int, bits: int) -> str:
    if bits <= 0:
        return ""
    return format(x ^ (x >> 1), f"0{bits}b")