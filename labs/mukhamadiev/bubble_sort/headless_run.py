"""Запуск и проверка сортировки без Tkinter."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
from ciao import Runtime, TraceEvent
from .automatos import BubbleController, BubbleView
from .contracts import ExecutionPhase, RunMode, StartRequest
from .program import build_program


@dataclass(frozen=True, slots=True)
class SortResult:
    values: tuple[int, ...]
    comparisons: int
    swaps: int
    trace: tuple[TraceEvent, ...]


def run_sort(values: Iterable[int], mode: RunMode = RunMode.AUTOMATIC) -> SortResult:
    """Выполняет Bubble Sort в Runtime и возвращает итог и трассу."""

    request = StartRequest(tuple(values), mode)
    sample = build_program()
    runtime = Runtime(sample.program)

    runtime.send(sample.view, BubbleView.start_clicked, request)
    runtime.run()

    if mode is RunMode.STEP_BY_STEP:
        while runtime.snapshot(sample.controller).context.phase is not ExecutionPhase.COMPLETED:
            runtime.send(sample.view, BubbleView.next_clicked)
            runtime.run()

    context = runtime.snapshot(sample.controller).context
    return SortResult(
        values=tuple(context.values),
        comparisons=context.comparisons,
        swaps=context.swaps,
        trace=runtime.trace,
    )


def main() -> None:
    examples = (
        (8, 3, 5, 1, 4, 2),
        (1, 2, 3, 4, 5),
        (9, 7, 5, 3, 1),
        (4, -2, 4, 0, -7),
        (),
        (42,),
    )

    for source in examples:
        result = run_sort(source, RunMode.AUTOMATIC)
        print(
            f"{list(source)} -> {list(result.values)} | "
            f"сравнений: {result.comparisons}, обменов: {result.swaps}"
        )


if __name__ == "__main__":
    main()
