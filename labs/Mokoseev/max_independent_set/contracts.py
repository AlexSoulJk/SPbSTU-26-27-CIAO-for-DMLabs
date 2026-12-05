from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

MAX_VERTICES = 10


class CalculationMode(str, Enum):

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class SnapshotPhase(str, Enum):

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    n: int
    edges: tuple[tuple[int, int], ...]
    mode: CalculationMode


@dataclass(frozen=True, slots=True)
class SetSnapshot:
    n: int
    edges: tuple[tuple[int, int], ...]
    mask: int  # сколько масок уже обработано; последняя обработанная = mask - 1
    y: tuple[int, ...]  # Y последней обработанной маски
    flag: bool  # isYIndependent(Y, k, E) для последней маски
    m: int
    x: tuple[int, ...]
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    n: int
    edges: tuple[tuple[int, int], ...]
    rows: tuple[tuple, ...]  # история обработанных масок
    m: int
    x: tuple[int, ...]
    processed: int
    total: int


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
    "MAX_VERTICES",
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "SetSnapshot",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
]