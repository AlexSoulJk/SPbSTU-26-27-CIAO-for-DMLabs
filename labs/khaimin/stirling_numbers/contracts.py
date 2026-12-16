from dataclasses import dataclass
from enum import IntEnum


class StirlingPhase(IntEnum):
    INIT = 1
    UPDATE = 2
    OUTER = 3
    FINISH = 4


@dataclass(frozen=True, slots=True)
class StartInput:
    m: int
    n: int


@dataclass(frozen=True, slots=True)
class StirlingSnapshot:
    m: int
    n: int
    d: int
    s: int
    i: int
    j: int
    values: tuple[int, ...]
    result: int | None
    phase: StirlingPhase
    ticks: int


@dataclass(frozen=True, slots=True)
class TicksPresentation:
    ticks: int


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    next_enabled: bool
    auto_enabled: bool


@dataclass(frozen=True, slots=True)
class StatusPresentation:
    text: str
