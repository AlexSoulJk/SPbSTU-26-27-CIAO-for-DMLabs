from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Phase(str, Enum):
    IDLE = "idle"
    RUN = "run"
    DONE = "done"


class Res(str, Enum):
    NONE = "none"
    ADD = "add"
    SKIP = "skip"


@dataclass(frozen=True, slots=True)
class Edge:
    u: int
    v: int
    w: int


@dataclass(frozen=True, slots=True)
class GraphData:
    p: int
    edges: tuple[Edge, ...]


@dataclass(frozen=True, slots=True)
class Snap:
    p: int
    edges: tuple[Edge, ...]
    mst: tuple[Edge, ...]
    skipped: tuple[Edge, ...]
    k: int
    last_e: Edge | None
    last_res: Res
    total_w: int
    step: int
    phase: Phase


@dataclass(frozen=True, slots=True)
class UiData:
    p: int
    edges: tuple[Edge, ...]
    mst: tuple[Edge, ...]
    skipped: tuple[Edge, ...]
    k: int
    last_e: Edge | None
    last_res: Res
    total_w: int
    step: int


@dataclass(frozen=True, slots=True)
class UiButtons:
    start: bool
    inp: bool
    next: bool
    reset: bool
    finish: bool


@dataclass(frozen=True, slots=True)
class UiStatus:
    text: str


__all__ = [
    "Edge",
    "GraphData",
    "Phase",
    "Res",
    "Snap",
    "UiButtons",
    "UiData",
    "UiStatus",
]