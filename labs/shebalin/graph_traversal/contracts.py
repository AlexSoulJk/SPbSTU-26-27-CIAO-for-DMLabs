"""Типизированные данные Controller, View и окна."""

from dataclasses import dataclass
from enum import Enum


class TraversalMode(str, Enum):
    BFS = "BFS"
    DFS = "DFS"


@dataclass(frozen=True, slots=True)
class StartInput:
    vertex_count: int
    edges: tuple[tuple[int, int], ...]
    source: int
    mode: TraversalMode

    def __post_init__(self) -> None:
        if self.vertex_count < 1:
            raise ValueError("В графе должна быть хотя бы одна вершина.")
        if not 1 <= self.source <= self.vertex_count:
            raise ValueError(f"Начальная вершина должна быть от 1 до {self.vertex_count}.")
        for u, v in self.edges:
            if not (1 <= u <= self.vertex_count and 1 <= v <= self.vertex_count):
                raise ValueError(f"Концы ребра ({u}, {v}) должны быть от 1 до {self.vertex_count}.")
            if u == v:
                raise ValueError(f"Петля ({u}, {v}) не допускается.")


@dataclass(frozen=True, slots=True)
class GraphSnapshot:
    request: StartInput
    current: int | None
    frontier: tuple[int, ...]
    marks: tuple[bool, ...]
    order: tuple[int, ...]
    tree_edges: tuple[tuple[int, int], ...]
    finished: bool


@dataclass(frozen=True, slots=True)
class ControlsPresentation:
    start_enabled: bool
    step_enabled: bool
    reset_enabled: bool
