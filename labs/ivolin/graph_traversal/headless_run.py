"""Контрольный запуск BFS/DFS исключительно через CIAO Runtime."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from ciao import Runtime
from .automatos.view import TraversalView
from .contracts import RunMode, StartInput, TraversalKind, expected_ticks
from .model import Graph
from .program import build_program


@dataclass(frozen=True)
class Result:
    """Результат headless-проверки обхода с трассой Runtime."""
    order: tuple[int, ...]
    marks: tuple[int | None, ...]
    processed: tuple[int, ...]
    controller_ticks: int
    view_ticks: int
    trace: tuple[Any, ...]


def run_traversal(request: StartInput) -> Result:
    """Выполняет обход через CIAO Runtime и сверяет счётчики tick."""
    graph = Graph.from_edges(request.vertices, request.edges)
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, TraversalView.start_clicked, request)
    acknowledged = 0
    for _ in range(10 * (graph.p + 2 * len(graph.edges) + 10)):
        runtime.run()
        c = runtime.snapshot(sample.controller).context
        v = runtime.snapshot(sample.view).context
        if c.finished:
            break
        if v.view_ticks > acknowledged * 2:
            if v.view_ticks != acknowledged * 2 + 2:
                raise AssertionError("Кадр View неполон либо отсутствует его подтверждение")
            runtime.send(sample.view, TraversalView.frame_presented)
            acknowledged += 1
        elif request.mode is RunMode.STEP:
            runtime.send(sample.view, TraversalView.next_clicked)
        else:
            raise AssertionError("Автоматический обход остановился без кадра")
    else:
        raise AssertionError("Превышено число шагов CIAO Runtime")
    runtime.run()
    c = runtime.snapshot(sample.controller).context
    v = runtime.snapshot(sample.view).context
    if not c.finished:
        raise AssertionError("Обход не завершился")
    reached = set(c.order)
    reached_edges = sum(a in reached and b in reached for a, b in graph.edges)
    expect_c, expect_v = expected_ticks(graph.p, len(reached), reached_edges)
    if (c.controller_ticks, v.view_ticks) != (expect_c, expect_v):
        raise AssertionError(f"Неверные счетчики: {(c.controller_ticks, v.view_ticks)} != {(expect_c, expect_v)}")
    return Result(tuple(c.order), tuple(c.marks[1:]), tuple(c.processed),
                  c.controller_ticks, v.view_ticks, tuple(runtime.trace))


def main() -> None:
    """Запускает демонстрацию алгоритма."""
    edges = ((1, 2), (1, 4), (2, 3), (2, 4), (3, 4))
    for kind in (TraversalKind.BFS, TraversalKind.DFS):
        r = run_traversal(StartInput(4, edges, 1, kind, RunMode.AUTOMATIC))
        print(f"{kind.value}: {' -> '.join(map(str, r.order))}")
        print(f"Controller tick: {r.controller_ticks}; View tick: {r.view_ticks}")


if __name__ == "__main__":
    main()
