"""Headless-запуск лабораторной «Слияние: включение» без Tkinter."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ciao import Runtime, TraceEvent

from . import (
    CalculationMode,
    InclusionView,
    InclusionViewContext,
    StartInput,
    build_program,
)


@dataclass(frozen=True)
class InclusionResult:
    included: bool
    res: int
    tick_count: int
    view: InclusionViewContext
    trace: tuple[TraceEvent, ...]


def run_inclusion(
    list_a: Sequence[int],
    list_b: Sequence[int],
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> InclusionResult:
    """Прогоняет проверку A ⊆ B через Runtime без GUI."""

    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(
        lab.view,
        InclusionView.init_clicked,
        StartInput(tuple(list_a), tuple(list_b), mode),
    )
    runtime.run(max_steps=100_000)

    while runtime.snapshot(lab.view).state in {
        InclusionView.ready_to_start,
        InclusionView.step_ready,
    }:
        runtime.send(lab.view, InclusionView.next_clicked)
        runtime.run(max_steps=100_000)

    ctrl_ctx = runtime.snapshot(lab.controller).context
    view_ctx = runtime.snapshot(lab.view).context
    return InclusionResult(
        included=ctrl_ctx.res == 1,
        res=ctrl_ctx.res,
        tick_count=ctrl_ctx.tick_count,
        view=view_ctx,
        trace=runtime.trace,
    )


def main() -> None:
    examples = (
        ((2, 5, 7), (1, 2, 4, 5, 7, 9)),
        ((2, 6), (1, 2, 4, 7)),
        ((), (1, 2, 3)),
    )
    for list_a, list_b in examples:
        result = run_inclusion(list_a, list_b)
        controller_ticks = sum(
            e.object_name == "controller" and e.operation == "tick"
            for e in result.trace
        )
        print(
            f"A={list(list_a)}, B={list(list_b)} -> "
            f"res={result.res} ({'A ⊆ B' if result.included else 'A ⊄ B'}), "
            f"tick={controller_ticks}"
        )


if __name__ == "__main__":
    main()
