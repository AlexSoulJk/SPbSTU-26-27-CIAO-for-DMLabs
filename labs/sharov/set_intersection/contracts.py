"""DTO типов данных визуализатора множеств."""

from dataclasses import dataclass
from enum import Enum


class Mode(str, Enum):
    STEP_BY_STEP = "step_by_step"
    RUN_TO_COMPLETION = "run_to_completion"


class Phase(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    a: tuple[int, ...]
    b: tuple[int, ...]
    mode: Mode


@dataclass(frozen=True, slots=True)
class Snapshot:
    a: tuple[int, ...]
    b: tuple[int, ...]
    i: int
    j: int
    last_i: int | None
    last_j: int | None
    result: tuple[int, ...]
    comparisons: int
    matched: bool
    phase: Phase


@dataclass(frozen=True, slots=True)
class DataPresentation:
    a: tuple[int, ...]
    b: tuple[int, ...]
    i: int
    j: int
    last_i: int | None
    last_j: int | None
    result: tuple[int, ...]
    comparisons: int
    matched: bool
    phase: Phase


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    show_start: bool
    inputs_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str
