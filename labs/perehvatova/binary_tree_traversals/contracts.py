from dataclasses import dataclass


@dataclass(frozen=True)
class StartInput:
    nodes: tuple[int | None, ...]
    mode: str


@dataclass(frozen=True)
class Frame:
    nodes: tuple[int | None, ...]
    mode: str
    p: int | None
    q: int | None
    stack: tuple[int, ...]
    visited: tuple[int, ...]
    active: int | None
    ticks: int
    message: str
    finished: bool = False
