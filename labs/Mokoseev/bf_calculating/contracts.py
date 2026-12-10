from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

MAX_SIZE = 10


class CalculationMode(str, Enum):

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class SnapshotPhase(str, Enum):

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    rows: tuple[tuple[int, ...], ...]  # матрица f, k строк по n элементов
    x: tuple[int, ...]  # вектор x длины n
    mode: CalculationMode


def needs_compare(request: StartInput) -> bool:
    return bool(request.rows) and bool(request.x)


@dataclass(frozen=True, slots=True)
class CompareStep:

    row: int
    col: int
    f_value: int
    x_value: int
    equal: bool


@dataclass(frozen=True, slots=True)
class SearchSnapshot:
    rows: tuple[tuple[int, ...], ...]
    x: tuple[int, ...]
    steps: tuple[CompareStep, ...]
    result: int | None
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    rows: tuple[tuple[int, ...], ...]
    x: tuple[int, ...]
    steps: tuple[CompareStep, ...]
    result: int | None


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    show_init: bool
    mode_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


__all__ = [
    "MAX_SIZE",
    "CalculationMode",
    "CompareStep",
    "ControlsPresentation",
    "DataPresentation",
    "SearchSnapshot",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "needs_compare",
]