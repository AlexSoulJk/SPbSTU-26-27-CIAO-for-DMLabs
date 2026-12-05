"""Headless-запуск лабораторной «Сортировка пузырьком» без Tkinter."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ciao import Runtime, TraceEvent

from . import (
    BubbleView,
    BubbleViewContext,
    CalculationMode,
    StartInput,
    build_program,
)


@dataclass(frozen=True)
class BubbleSortResult:
    sorted_values: tuple[int, ...]
    comparisons: int
    swaps: int
    tick_count: int
    view: BubbleViewContext
    trace: tuple[TraceEvent, ...]


def run_bubble_sort(
    values: Sequence[int],
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> BubbleSortResult:
    """Прогоняет сортировку пузырьком через Runtime без GUI."""

    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(
        lab.view,
        BubbleView.init_clicked,
        StartInput(tuple(values), mode),
    )
    runtime.run(max_steps=100_000)

    while runtime.snapshot(lab.view).state in {
        BubbleView.ready_to_start,
        BubbleView.step_ready,
    }:
        runtime.send(lab.view, BubbleView.next_clicked)
        runtime.run(max_steps=100_000)

    ctrl_ctx = runtime.snapshot(lab.controller).context
    view_ctx = runtime.snapshot(lab.view).context
    return BubbleSortResult(
        sorted_values=tuple(ctrl_ctx.values),
        comparisons=ctrl_ctx.comparisons,
        swaps=ctrl_ctx.swaps,
        tick_count=ctrl_ctx.tick_count,
        view=view_ctx,
        trace=runtime.trace,
    )


def main() -> None:
    examples = (
        (5, 1, 4, 2, 8, 3),
        (5, 4, 3, 2, 1),
        (42,),
        (),
    )
    for values in examples:
        result = run_bubble_sort(values)
        controller_ticks = sum(
            e.object_name == "controller" and e.operation == "tick"
            for e in result.trace
        )
        print(
            f"A={list(values)} -> {list(result.sorted_values)} "
            f"(сравнений={result.comparisons}, обменов={result.swaps}, "
            f"tick={controller_ticks})"
        )


if __name__ == "__main__":
    main()
