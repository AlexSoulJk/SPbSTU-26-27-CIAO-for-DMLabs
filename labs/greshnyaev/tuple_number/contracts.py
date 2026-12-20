"""DTO и разбор входа алгоритма 3.5.1 «Вычисление числа»."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Когда Controller получает следующий tick."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"

    @property
    def title(self) -> str:
        return "Пошагово" if self is CalculationMode.STEP_BY_STEP else "Автоматически"

    @classmethod
    def from_title(cls, title: str) -> CalculationMode:
        for mode in cls:
            if mode.title == title:
                return mode
        raise ValueError(f"Неизвестный режим запуска: {title!r}")


class AlgorithmPhase(str, Enum):
    """Семантическая фаза снимка Controller."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Полное описание доступных действий и полей ввода."""

    input_enabled: bool
    mode_enabled: bool
    show_start: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


def idle_controls() -> ControlsPresentation:
    return ControlsPresentation(True, True, True, False, False, False, False)


def busy_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, False, False)


def running_step_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, True, True, False, False)


def busy_step_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, True, False, False, False)


def completed_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, True, True)


def final_controls() -> ControlsPresentation:
    return ControlsPresentation(False, False, False, False, False, False, False)


def parse_bits(text: str) -> tuple[int, ...]:
    """Принимает ``1011``, ``1 0 1 1``, ``1, 0, 1, 1`` или запись в скобках."""

    raw = text.strip()
    if not raw:
        raise ValueError("Введите непустой набор битов")
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1].strip()
    if not raw:
        raise ValueError("Кортеж не должен быть пустым")
    if re.search(r"[\s,;]+", raw):
        tokens = [token for token in re.split(r"[\s,;]+", raw) if token]
    else:
        tokens = list(raw)
    if any(token not in {"0", "1"} for token in tokens):
        raise ValueError("Каждый элемент кортежа должен быть 0 или 1")
    return tuple(int(token) for token in tokens)


@dataclass(frozen=True, slots=True)
class StartInput:
    """Вход: x = (x1, ..., xn), xi ∈ {0, 1}; n >= 1 и режим продвижения."""

    bits: tuple[int, ...]
    mode: CalculationMode = CalculationMode.STEP_BY_STEP

    def __post_init__(self) -> None:
        if not isinstance(self.bits, tuple):
            raise ValueError("Кортеж битов должен быть кортежем")
        if not self.bits:
            raise ValueError("Кортеж должен содержать хотя бы один бит")
        if any(type(bit) is not int or bit not in (0, 1) for bit in self.bits):
            raise ValueError("Каждый элемент кортежа должен быть 0 или 1")
        if not isinstance(self.mode, CalculationMode):
            raise ValueError("Неизвестный режим вычисления")


@dataclass(frozen=True, slots=True)
class TupleSnapshot:
    """Снимок Controller: x, i, d и последнее выполненное вычисление."""

    bits: tuple[int, ...]
    index: int
    value: int
    previous_value: int | None
    current_bit: int | None
    tick_count: int
    phase: AlgorithmPhase
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class TupleDataPresentation:
    """Представление для окна и веб-страницы."""

    bits: tuple[int, ...]
    processed: int
    value: int
    previous_value: int | None
    current_bit: int | None
    tick_count: int
    phase: AlgorithmPhase
    mode: CalculationMode

    @property
    def n(self) -> int:
        return len(self.bits)

    @property
    def next_index(self) -> int:
        return min(self.processed + 1, self.n + 1)

    @property
    def binary_string(self) -> str:
        return "".join(str(bit) for bit in self.bits)


__all__ = [
    "AlgorithmPhase",
    "CalculationMode",
    "ControlsPresentation",
    "StartInput",
    "StatusPresentation",
    "TupleDataPresentation",
    "TupleSnapshot",
    "busy_controls",
    "busy_step_controls",
    "completed_controls",
    "final_controls",
    "idle_controls",
    "running_step_controls",
    "parse_bits",
]
