from dataclasses import dataclass
from enum import Enum


class TraversalMode(str, Enum):
    BFS = "Поиск в ширину (BFS — очередь)"
    DFS = "Поиск в глубину (DFS — стек)"


@dataclass(frozen=True, slots=True)
class StartInput:
    p: int
    v: int
    adj: tuple[int, ...]
    first: tuple[int, ...]
    edges: tuple[tuple[int, int], ...]
    directed: bool
    mode: TraversalMode


@dataclass(frozen=True, slots=True)
class TraversalSnapshot:
    p: int
    edges: tuple[tuple[int, int], ...]
    directed: bool
    mode: TraversalMode
    u: int
    buffer: tuple[int, ...]
    l: int
    r: int
    marks: tuple[int, ...]
    order: tuple[int, ...]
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
