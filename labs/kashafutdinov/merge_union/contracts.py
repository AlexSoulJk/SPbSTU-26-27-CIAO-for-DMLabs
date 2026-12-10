"""DTO и типы данных лабораторной «Слияние: объединение»."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Режим выполнения визуализации."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class StepAction(str, Enum):
    """Тип выполненного шага алгоритма из отчёта (переменная act)."""

    INIT = "INIT"
    FROM_A = "FROM_A"
    FROM_B = "FROM_B"
    BOTH = "BOTH"
    TAIL_A = "TAIL_A"
    TAIL_B = "TAIL_B"
    END = "END"


class SnapshotPhase(str, Enum):
    """Фаза жизненного цикла вычисления."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Входные упорядоченные множества A и B и выбранный режим."""

    list_a: tuple[int, ...]
    list_b: tuple[int, ...]
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class UnionSnapshot:
    """Снимок состояния Controller, передаваемый через draw(...)."""

    list_a: tuple[int, ...]
    list_b: tuple[int, ...]
    list_c: tuple[int, ...]
    pa: int
    pb: int
    q: int
    act: StepAction
    tick_count: int
    step_count: int
    compared_a_index: int | None
    compared_b_index: int | None
    added_value: int | None
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class PaintRange:
    """Примитив paint(y, x1, x2, color) из отчёта (1-индексация)."""

    row: int
    start: int
    end: int
    color: str


@dataclass(frozen=True, slots=True)
class PointerMark:
    """Примитив pointer(y, x, label) из отчёта (1-индексация)."""

    row: int
    index: int
    label: str


@dataclass(frozen=True, slots=True)
class DataPresentation:
    """Данные и примитивы отрисовки кадра для Window."""

    list_a: tuple[int, ...]
    list_b: tuple[int, ...]
    list_c: tuple[int, ...]
    pa: int
    pb: int
    q: int
    act: StepAction
    tick_count: int
    step_count: int
    paints: tuple[PaintRange, ...]
    pointers: tuple[PointerMark, ...]
    caption: str


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    """Состояние видимости и доступности элементов управления."""

    show_init: bool
    inputs_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    """Текст статусной строки окна."""

    text: str


__all__ = [
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "PaintRange",
    "PointerMark",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepAction",
    "UnionSnapshot",
]
