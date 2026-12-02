"""Execute Warshall through CIAO Runtime, not the legacy build_history()."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ciao import Runtime

from .automatos.controller import WarshallController
from .automatos.view import WarshallView
from .contracts import Matrix, RunMode, StartInput, expected_ticks
from .program import build_program


@dataclass(frozen=True)
class Result:
    closure: Matrix
    checked: int
    added: int
    controller_ticks: int
    view_ticks: int
    trace: tuple[Any, ...]


def run_warshall(matrix: Matrix, mode: RunMode = RunMode.AUTOMATIC) -> Result:
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, WarshallView.start_clicked, StartInput(matrix, mode))
    runtime.run()

    if mode is RunMode.STEP:
        max_clicks = len(matrix) ** 3 + 2
        for _ in range(max_clicks):
            snap = runtime.snapshot(sample.controller)
            if snap.context.finished:
                break
            runtime.send(sample.view, WarshallView.next_clicked)
            runtime.run()

    controller = runtime.snapshot(sample.controller).context
    view = runtime.snapshot(sample.view).context
    result = Result(
        closure=tuple(tuple(row) for row in controller.closure),
        checked=controller.checked,
        added=controller.added,
        controller_ticks=controller.controller_ticks,
        view_ticks=view.view_ticks,
        trace=runtime.trace,
    )
    if controller.finished and (result.controller_ticks, result.view_ticks) != expected_ticks(len(matrix)):
        raise AssertionError("CIAO tick counts do not match the automaton model")
    return result


def main() -> None:
    examples = {
        "Цепочка 1-2-3": ((0, 1, 0), (0, 0, 1), (0, 0, 0)),
        "Цикл": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    }
    for title, matrix in examples.items():
        result = run_warshall(matrix)
        print(title)
        print("R:", *matrix, sep="\n")
        print("T:", *result.closure, sep="\n")
        print(
            f"Controller tick: {result.controller_ticks}; "
            f"View tick: {result.view_ticks}; "
            f"updates: {result.checked}; added pairs: {result.added}"
        )
        print()


if __name__ == "__main__":
    main()
