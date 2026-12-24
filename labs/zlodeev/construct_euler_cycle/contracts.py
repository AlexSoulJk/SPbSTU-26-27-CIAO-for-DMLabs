from __future__ import annotations
from collections import deque
from dataclasses import dataclass

Edge = tuple[int, int]


@dataclass(frozen=True, slots=True)
class StartInput:
    p: int
    v0: int
    edges: tuple[Edge, ...]


@dataclass(frozen=True, slots=True)
class DataPresentation:
    highlight: int | None
    cycle: tuple[int, ...]
    message: str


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


def validate_graph(p: int, v0: int, edges: tuple[Edge, ...]) -> None:
    if p < 1:
        raise ValueError("Число вершин p должно быть не меньше 1")
    if not 1 <= v0 <= p:
        raise ValueError(f"Стартовая вершина v0={v0} вне диапазона 1..{p}")
    if not edges:
        raise ValueError("В графе нет рёбер: для эйлерова цикла нужно q >= 1")
    for x, y in edges:
        if not (1 <= x <= p and 1 <= y <= p):
            raise ValueError(f"Ребро {x}-{y} вне диапазона вершин 1..{p}")
        if x == y:
            raise ValueError(f"Петля при вершине {x} не допускается")
    deg = [0] * (p + 1)
    adj: dict[int, list[int]] = {i: [] for i in range(1, p + 1)}
    for x, y in edges:
        deg[x] += 1
        deg[y] += 1
        adj[x].append(y)
        adj[y].append(x)
    odd = [x for x in range(1, p + 1) if deg[x] % 2]
    if odd:
        raise ValueError(
            "Вершины нечётной степени: " + ", ".join(map(str, odd))
            + " — граф не эйлеров")
    seen = {v0}
    queue = deque([v0])
    while queue:
        x = queue.popleft()
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                queue.append(y)
    outside = [x for x in range(1, p + 1) if deg[x] > 0 and x not in seen]
    if outside:
        if deg[v0] == 0:
            raise ValueError(
                f"Стартовая вершина {v0} изолирована, а в графе есть рёбра")
        raise ValueError(
            "Граф несвязен: вершины " + ", ".join(map(str, outside))
            + " недостижимы из стартовой")


__all__ = ["Edge", "StartInput", "DataPresentation", "ControlsPresentation",
           "StatusPresentation", "INITIAL_CONTROLS", "WAITING_CONTROLS",
           "DONE_CONTROLS", "validate_graph"]