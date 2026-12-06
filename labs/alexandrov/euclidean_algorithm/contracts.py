
"""Общие DTO визуализатора алгоритма Евклида."""

from dataclasses import dataclass
from enum import Enum


class CalculationMode(str, Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class SnapshotPhase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    a: int
    b: int
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class EuclideanSnapshot:
    a: int
    b: int
    r: int | None
    iterations: int
    tick_count: int
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    a: int
    b: int
    r: int | None
    iterations: int
    tick_count: int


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
