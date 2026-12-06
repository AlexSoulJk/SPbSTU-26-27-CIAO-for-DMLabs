"""Типизированные сообщения Controller/View/Window для BFS/DFS."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class RunMode(str, Enum):
    """Режим выполнения обхода: по шагам или автоматически."""
    STEP = "step"
    AUTOMATIC = "automatic"


class TraversalKind(str, Enum):
    """Алгоритм обхода графа: поиск в ширину либо в глубину."""
    BFS = "BFS"
    DFS = "DFS"


@dataclass(frozen=True, slots=True)
class StartInput:
    """Проверяемые входные данные нового запуска визуализатора."""
    vertices: int
    edges: tuple[tuple[int, int], ...]
    start_vertex: int = 1
    kind: TraversalKind = TraversalKind.BFS
    mode: RunMode = RunMode.STEP


@dataclass(frozen=True, slots=True)
class TraversalSnapshot:
    """Неизменяемый снимок математической модели на одном шаге."""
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
    """Снимок модели и счётчик переходов автомата View."""
    snapshot: TraversalSnapshot
    view_ticks: int


def parse_edges(text: str) -> tuple[tuple[int, int], ...]:
    """Разбирает рёбра из строк вида `1 2`, `1,2`, `(1,2)` или `1-2`."""
    # Явные варианты разделителя не дают проглотить знак отрицательного номера.
    edge_pattern = re.compile(
        r"(?:\(\s*)?(\d+)(?:\s*,\s*|\s+-\s+|-(?=\d)|\s+)(\d+)\s*\)?"
    )
    items: list[tuple[int, int]] = []
    for raw in re.split(r"[;\n]+", text):
        part = raw.strip()
        if not part:
            continue
        match = edge_pattern.fullmatch(part)
        if match is None or part.startswith('(') != part.endswith(')'):
            if re.search(r"(?<!\d)-\d+", part):
                raise ValueError(f"Отрицательные номера вершин запрещены: {part!r}")
            raise ValueError(
                f"Неверная запись ребра {part!r}. "
                "Введите два положительных номера, например: 1 2 или (1, 2)."
            )
        a, b = int(match.group(1)), int(match.group(2))
        if a == 0 or b == 0:
            raise ValueError(f"Номера вершин начинаются с 1: {part!r}")
        items.append((a, b))
    return tuple(items)


def expected_ticks(p: int, reached_vertices: int, reached_edges: int) -> tuple[int, int]:
    """Вычисляет ожидаемое количество tick Controller и View для компоненты."""
    return p + 1 + 2 * reached_vertices + 4 * reached_edges, 2 * reached_vertices
