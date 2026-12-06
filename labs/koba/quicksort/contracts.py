"""DTO и типы данных лабораторной «Быстрая сортировка»."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Режим выполнения визуализации."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class StepAction(str, Enum):
    """Тип выполненного шага алгоритма (переменная act)."""

    INIT = "INIT"
    PARTITION_START = "PARTITION_START"
    SWAP = "SWAP"
    SKIP = "SKIP"
    PLACE_PIVOT = "PLACE_PIVOT"
    END = "END"


class SnapshotPhase(str, Enum):
    """Фаза жизненного цикла вычисления."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Входной числовой массив A и выбранный режим."""

    array: tuple[int, ...]
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class QuicksortSnapshot:
    """Снимок состояния Controller, передаваемый через draw(...)."""

    array: tuple[int, ...]
    l: int
    r: int
    i: int
    j: int
    pivot: int | None
    pivot_pos: int | None
    stack: tuple[tuple[int, int], ...]
    fixed_indices: tuple[int, ...]
    act: StepAction
    tick_count: int
    step_count: int
    compared_index: int | None
    compared_value: int | None
    swapped_pair: tuple[int, int] | None
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class PaintRange:
    """Примитив закраски диапазона ячеек [start..end] (1-индексация)."""

    start: int
    end: int
    color: str


@dataclass(frozen=True, slots=True)
class PointerMark:
    """Примитив указателя на ячейку index (0..n), side: 'top' | 'bottom'."""

    index: int
    label: str
    side: str = "top"


@dataclass(frozen=True, slots=True)
class DataPresentation:
    """Данные и примитивы отрисовки кадра для Window."""

    array: tuple[int, ...]
    l: int
    r: int
    i: int
    j: int
    pivot: int | None
    stack: tuple[tuple[int, int], ...]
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
    "QuicksortSnapshot",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepAction",
]
