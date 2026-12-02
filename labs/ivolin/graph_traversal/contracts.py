"""Типизированные сообщения Controller/View/Window для BFS/DFS."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class RunMode(str, Enum):
    STEP = "step"
    AUTOMATIC = "automatic"


class TraversalKind(str, Enum):
    BFS = "BFS"
    DFS = "DFS"


@dataclass(frozen=True, slots=True)
class StartInput:
    vertices: int
    edges: tuple[tuple[int, int], ...]
    start_vertex: int = 1
    kind: TraversalKind = TraversalKind.BFS
    mode: RunMode = RunMode.STEP


@dataclass(frozen=True, slots=True)
class TraversalSnapshot:
    vertices: int
    edges: tuple[tuple[int, int], ...]
    kind: TraversalKind
    current: int | None
    neighbor: int | None
    frontier: tuple[int, ...]
    marks: tuple[int | None, ...]
    order: tuple[int, ...]
    processed: tuple[int, ...]
    l: int
    r: int
    i: int
    k: int | None
    controller_ticks: int
    message: str
    finished: bool


@dataclass(frozen=True, slots=True)
class TraversalPresentation:
    snapshot: TraversalSnapshot
    view_ticks: int


def parse_edges(text: str) -> tuple[tuple[int, int], ...]:
    """Ввод: '1 2', '1,2', '(1,2)', '1-2'; строки/; разделяют рёбра."""
    items: list[tuple[int, int]] = []
    for raw in re.split(r"[;\n]+", text):
        part = raw.strip()
        if not part:
            continue
        match = re.fullmatch(r"\(?\s*(\d+)\s*[,\s-]+\s*(\d+)\s*\)?", part)
        if not match:
            raise ValueError(f"Неверная запись ребра: {part!r}. Пример: 1 2")
        items.append((int(match.group(1)), int(match.group(2))))
    return tuple(items)


def expected_ticks(p: int, reached_vertices: int, reached_edges: int) -> tuple[int, int]:
    return p + 1 + 2 * reached_vertices + 4 * reached_edges, 2 * reached_vertices
