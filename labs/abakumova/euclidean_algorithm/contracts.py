"""DTO алгоритма Евклида."""

from __future__ import annotations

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
class EuclidStepRecord:
    step_num: int
    dividend: int
    divisor: int
    quotient: int
    remainder: int


@dataclass(frozen=True, slots=True)
class EuclidSnapshot:
    a: int
    b: int
    remainder: int | None
    gcd: int | None
    tick_count: int
    history: tuple[EuclidStepRecord, ...]
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    a: int
    b: int
    remainder: int | None
    gcd: int | None
    tick_count: int
    history: tuple[EuclidStepRecord, ...]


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
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "EuclidSnapshot",
    "EuclidStepRecord",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
]
