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


def drive_to_completion(runtime: Runtime, sample: object, size: int, mode: RunMode) -> None:
    """Headless подтверждает каждый кадр немедленно вместо задержки Tkinter.

    Это тот же внешний сигнал frame_presented, что отправляет окно.
    Математические переходы и счетчики остаются внутри настоящего CIAO Runtime.
    """
    acknowledged = 0
    for _ in range(4 * (size ** 3 + 2)):
        runtime.run()
        controller = runtime.snapshot(sample.controller).context
        view = runtime.snapshot(sample.view).context

        if view.view_ticks > acknowledged:
            if view.view_ticks != acknowledged + 1:
                raise AssertionError("View отправил несколько кадров без подтверждения")
            runtime.send(sample.view, WarshallView.frame_presented)
            acknowledged += 1
            continue

        # После ACK финального кадра Controller достигает completed.
        if controller.finished:
            return

        if mode is RunMode.STEP:
            runtime.send(sample.view, WarshallView.next_clicked)
        else:
            raise AssertionError("В автоматическом режиме Runtime остановился без кадра")
    raise AssertionError("Превышено допустимое число шагов headless-драйвера")


def run_warshall(matrix: Matrix, mode: RunMode = RunMode.AUTOMATIC) -> Result:
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, WarshallView.start_clicked, StartInput(matrix, mode))
    drive_to_completion(runtime, sample, len(matrix), mode)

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
