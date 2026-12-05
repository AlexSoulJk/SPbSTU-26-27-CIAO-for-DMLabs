from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

MAX_HEAP_SIZE = 15


class CalculationMode(str, Enum):

    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class SnapshotPhase(str, Enum):

    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    values: tuple[int, ...]  # куча A, A[1] = values[0]
    index: int  # i, 1-based
    key: int  # k
    mode: CalculationMode


def needs_sift(request: StartInput) -> bool:
    i = request.index
    if request.key < request.values[i - 1]:
        return False
    return i > 1 and request.values[i // 2 - 1] < request.key


@dataclass(frozen=True, slots=True)
class SwapStep:

    child: int
    parent: int
    values: tuple[int, ...]  # массив после обмена


@dataclass(frozen=True, slots=True)
class HeapSnapshot:
    values: tuple[int, ...]
    index: int  # текущее i
    key: int
    steps: tuple[SwapStep, ...]
    failed: bool
    phase: SnapshotPhase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    values: tuple[int, ...]
    index: int
    key: int
    steps: tuple[SwapStep, ...]
    failed: bool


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
    "MAX_HEAP_SIZE",
    "CalculationMode",
    "ControlsPresentation",
    "DataPresentation",
    "HeapSnapshot",
    "SnapshotPhase",
    "StartInput",
    "StatusPresentation",
    "SwapStep",
    "needs_sift",
]