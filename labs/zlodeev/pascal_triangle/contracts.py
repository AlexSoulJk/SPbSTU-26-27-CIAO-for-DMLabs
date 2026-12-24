from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class PascalPhase(str, Enum):
    IDLE = "idle"
    CHECKING = "checking"
    INITIALIZING = "initializing"
    RUNNING = "running"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class StartInput:
    m: int
    n: int


@dataclass(frozen=True, slots=True)
class PascalSnapshot:
    phase: PascalPhase
    m: int
    n: int
    k: int
    i: int
    j: int
    A: tuple[int, ...]
    u: int | None
    v: int | None
    R: int | None


@dataclass(frozen=True, slots=True)
class DataPresentation:
    phase: PascalPhase
    m: int
    n: int
    k: int
    i: int
    j: int
    A: tuple[int, ...]
    u: int | None
    v: int | None
    R: int | None
    message: str
    rows: tuple[tuple[int, ...], ...] = ()


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    show_start: bool
    input_enabled: bool
    show_next: bool
    next_enabled: bool
    show_reset: bool
    show_finish: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str


INITIAL_CONTROLS = ControlsPresentation(True, True, False, False, False, False)
WAITING_CONTROLS = ControlsPresentation(False, False, True, True, True, True)
DONE_CONTROLS = ControlsPresentation(True, True, False, False, True, False)

__all__ = ["PascalPhase", "StartInput", "PascalSnapshot", "DataPresentation",
           "ControlsPresentation", "StatusPresentation",
           "INITIAL_CONTROLS", "WAITING_CONTROLS", "DONE_CONTROLS"]