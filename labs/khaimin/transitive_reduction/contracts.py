from dataclasses import dataclass
from enum import IntEnum


class ReductionPhase(IntEnum):
    COPY = 1
    CLOSURE = 2
    REACH2 = 3
    RESULT = 4


@dataclass(frozen=True, slots=True)
class StartInput:
    adjacency: tuple[tuple[int, ...], ...]


@dataclass(frozen=True, slots=True)
class ReductionSnapshot:
    adjacency: tuple[tuple[int, ...], ...]
    closure: tuple[tuple[int, ...], ...]
    reach2: tuple[tuple[int, ...], ...]
    reduction: tuple[tuple[int, ...], ...]
    phase: ReductionPhase
    i: int
    k: int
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
