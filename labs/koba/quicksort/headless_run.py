"""Headless-запуск лабораторной «Быстрая сортировка» без Tkinter."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ciao import Runtime, TraceEvent

from . import (
    CalculationMode,
    QuicksortView,
    QuicksortViewContext,
    StartInput,
    build_program,
)


@dataclass(frozen=True)
class QuicksortResult:
    sorted_array: tuple[int, ...]
    step_count: int
    tick_count: int
    view: QuicksortViewContext
    trace: tuple[TraceEvent, ...]


def run_quicksort(
    array: Sequence[int],
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> QuicksortResult:
    """Прогоняет быструю сортировку через Runtime без GUI."""

    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(
        lab.view,
        QuicksortView.init_clicked,
        StartInput(tuple(array), mode),
    )
    runtime.run(max_steps=100_000)

    while runtime.snapshot(lab.view).state in {
        QuicksortView.ready_to_start,
        QuicksortView.step_ready,
    }:
        runtime.send(lab.view, QuicksortView.next_clicked)
        runtime.run(max_steps=100_000)

    ctrl_ctx = runtime.snapshot(lab.controller).context
    view_ctx = runtime.snapshot(lab.view).context
    return QuicksortResult(
        sorted_array=tuple(ctrl_ctx.array),
        step_count=ctrl_ctx.step_count,
        tick_count=ctrl_ctx.tick_count,
        view=view_ctx,
        trace=runtime.trace,
    )


def main() -> None:
    examples = (
        (8, 15, 24, 18, 9, 49, 20),
        (9, 7, 5, 3, 1),
        (5, 3, 5, 2, 3, 1),
        (42,),
        (),
    )
    for arr in examples:
        result = run_quicksort(arr)
        controller_ticks = sum(
            e.object_name == "controller" and e.operation == "tick"
            for e in result.trace
        )
        print(
            f"A={list(arr)} -> sorted={list(result.sorted_array)}, "
            f"steps={result.step_count}, tick={controller_ticks}"
        )


if __name__ == "__main__":
    main()
