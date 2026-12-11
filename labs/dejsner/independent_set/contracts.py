
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


Matrix = tuple[tuple[int, ...], ...]
Vector = tuple[int, ...]


class CalculationMode(str, Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class SnapshotPhase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    p: int
    A: Matrix
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class SelectInput:
    p: int
    L: Vector
    D: Vector


@dataclass(frozen=True, slots=True)
class SelectResult:
    u: int


@dataclass(frozen=True, slots=True)
class RemoveInput:
    p: int
    u: int
    A: Matrix
    L: Vector
    D: Vector
    cnt: int


@dataclass(frozen=True, slots=True)
class RemoveResult:
    L: Vector
    D: Vector
    cnt: int


@dataclass(frozen=True, slots=True)
class GraphSnapshot:
    A: Matrix
    L: Vector
    D: Vector
    X: Vector
    u: int
    res: int
    cnt: int
    s: int
    tick_count: int
    view_tick_count: int
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    A: Matrix
    L: Vector
    D: Vector
    X: Vector
    u: int
    res: int
    s: int
    tick_count: int
    view_tick_count: int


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
    "Matrix",
    "Vector",
    "CalculationMode",
    "SnapshotPhase",
    "StartInput",
    "SelectInput",
    "SelectResult",
    "RemoveInput",
    "RemoveResult",
    "GraphSnapshot",
    "DataPresentation",
    "ControlsPresentation",
    "StatusPresentation",
]
