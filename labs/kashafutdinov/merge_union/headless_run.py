"""Headless-запуск лабораторной «Слияние: объединение» без Tkinter."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ciao import Runtime, TraceEvent

from . import (
    CalculationMode,
    StartInput,
    UnionView,
    UnionViewContext,
    build_program,
)


@dataclass(frozen=True)
class UnionResult:
    list_c: tuple[int, ...]
    tick_count: int
    view: UnionViewContext
    trace: tuple[TraceEvent, ...]


def run_union(
    list_a: Sequence[int],
    list_b: Sequence[int],
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> UnionResult:
    """Прогоняет построение C = A ∪ B через Runtime без GUI."""

    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(
        lab.view,
        UnionView.init_clicked,
        StartInput(tuple(list_a), tuple(list_b), mode),
    )
    runtime.run(max_steps=100_000)

    while runtime.snapshot(lab.view).state in {
        UnionView.ready_to_start,
        UnionView.step_ready,
    }:
        runtime.send(lab.view, UnionView.next_clicked)
        runtime.run(max_steps=100_000)

    ctrl_ctx = runtime.snapshot(lab.controller).context
    view_ctx = runtime.snapshot(lab.view).context
    return UnionResult(
        list_c=tuple(ctrl_ctx.list_c),
        tick_count=ctrl_ctx.tick_count,
        view=view_ctx,
        trace=runtime.trace,
    )


def main() -> None:
    examples = (
        ((1, 3, 5, 8), (2, 3, 6)),
        ((2, 4, 6), (2, 4, 6)),
        ((), (1, 4, 9)),
    )
    for list_a, list_b in examples:
        result = run_union(list_a, list_b)
        controller_ticks = sum(
            e.object_name == "controller" and e.operation == "tick"
            for e in result.trace
        )
        print(
            f"A={list(list_a)}, B={list(list_b)} -> "
            f"C={list(result.list_c)}, tick={controller_ticks}"
        )


if __name__ == "__main__":
    main()
