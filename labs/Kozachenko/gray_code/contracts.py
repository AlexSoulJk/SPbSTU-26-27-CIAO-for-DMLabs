"""DTO для визуализатора Кода Грея (1.3.4)."""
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
    mode: str  # "step" или "auto"


@dataclass(frozen=True, slots=True)
class GraySnapshot:
    n: int
    codes: tuple[str, ...]      # все коды (включая начальный 000..0)
    current: int                # индекс текущей строки
    i: int                      # текущий шаг (1..2^n-1)
    p: int                      # позиция изменяемого бита
    ticks: int                  # счётчик вычислительных тиков
    phase: Phase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    n: int
    codes: tuple[str, ...]
    current: int
    i: int
    p: int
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
    """Возвращает текст ошибки или None, если n корректно."""
    if n < 1 or n > 8:
        return f"Ошибка: n должно быть от 1 до 8 (получено {n})."
    return None