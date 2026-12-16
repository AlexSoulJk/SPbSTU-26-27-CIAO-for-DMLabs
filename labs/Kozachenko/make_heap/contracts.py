"""DTO для визуализатора Окучивания """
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
    values: tuple[int, ...]
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class HeapSnapshot:
    values: tuple[int, ...]
    i: int
    l: int
    r: int
    m: int
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    values: tuple[int, ...]
    i: int
    m: int
    phase: SnapshotPhase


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