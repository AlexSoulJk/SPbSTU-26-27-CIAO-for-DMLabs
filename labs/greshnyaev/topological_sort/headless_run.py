"""Консольный прогон топологической сортировки на примере из описания."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import Runtime

from labs.greshnyaev.topological_sort import StartInput, build_sample
from labs.greshnyaev.topological_sort.automatos import TopologicalView
from labs.greshnyaev.topological_sort.contracts import CalculationMode
from labs.greshnyaev.topological_sort.parsing import (
    DEFAULT_MATRIX_TEXT,
    DEFAULT_N,
    DEFAULT_ORDER_TEXT,
    parse_input,
)


def run(
    request: StartInput,
    *,
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> tuple[int, ...]:
    """Выполняет программу и возвращает W — линейное дополнение порядка."""

    request = StartInput(request.n, request.order, request.relation, mode)
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, TopologicalView.start_clicked, request)
    runtime.run()
    context = runtime.snapshot(sample.controller).context
    result = tuple(context.result[: context.w])
    print(
        f"W = {result}; tick Controller = {context.tick_count}; "
        f"k = {context.k}, w = {context.w}; "
        f"состояние={runtime.snapshot(sample.controller).state.name}"
    )
    return result


def main() -> None:
    default = parse_input(str(DEFAULT_N), DEFAULT_ORDER_TEXT, DEFAULT_MATRIX_TEXT)
    run(default)


if __name__ == "__main__":
    main()


__all__ = ["run", "main"]
