"""DTO алгоритма построения двоичного кода числа."""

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
    number: int
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class BinaryStepRecord:
    step_num: int
    dividend: int
    quotient: int
    bit: int


@dataclass(frozen=True, slots=True)
class BinarySnapshot:
    original: int
    current: int
    last_bit: int | None
    bits: tuple[int, ...]
    tick_count: int
    history: tuple[BinaryStepRecord, ...]
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    original: int
    current: int
    last_bit: int | None
    bits: tuple[int, ...]
    tick_count: int
    history: tuple[BinaryStepRecord, ...]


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
    "BinarySnapshot",
    "BinaryStepRecord",
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
]
