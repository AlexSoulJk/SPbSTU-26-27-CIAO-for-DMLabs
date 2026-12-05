"""DTO и типы данных лабораторной «Сортировка пузырьком»."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    """Режим выполнения визуализации."""

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class StepAction(str, Enum):
    """Событие текущего кадра сортировки."""

    INIT = "INIT"
    SWAP = "SWAP"
    NO_SWAP = "NO_SWAP"
    DONE = "DONE"


class SnapshotPhase(str, Enum):
    """Фаза жизненного цикла вычисления."""

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Входной массив целых чисел и режим выполнения."""

    values: tuple[int, ...]
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class BubbleSnapshot:
    """Снимок состояния Controller, передаваемый через draw(...)."""

    values: tuple[int, ...]
    i: int
    j: int
    compared_j: int | None
    compared_left: int | None
    compared_right: int | None
    sorted_tail: int
    comparisons: int
    swaps: int
    tick_count: int
    step_count: int
    act: StepAction
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    """Данные для примитива show_array(A, j) и отрисовки в Window."""

    values: tuple[int, ...]
    i: int
    j: int
    compared_j: int | None
    sorted_tail: int
    comparisons: int
    swaps: int
    tick_count: int
    step_count: int
    act: StepAction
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
    "BubbleSnapshot",
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "StepAction",
]
