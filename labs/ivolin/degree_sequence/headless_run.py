"""Выполняет CIAO Runtime."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from ciao import Runtime
from .automatos.view import DegreeView
from .contracts import RunMode, StartInput, expected_ticks
from .program import build_program


@dataclass(frozen=True)
class Result:
    """Итог головного запуска алгоритма и измеренные счётчики."""
    original: tuple[int, ...]
    verdict: str
    reason: str
    edges: tuple[tuple[int, int], ...]
    remaining: tuple[tuple[int, int], ...]
    rounds: int
    controller_ticks: int
    view_ticks: int
    trace: tuple[Any, ...]


def run_degree_sequence(degrees: tuple[int, ...], mode: RunMode = RunMode.AUTOMATIC) -> Result:
    """Выполняет критерий степенной последовательности без графического интерфейса."""
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, DegreeView.start_clicked, StartInput(degrees, mode))
    confirmed = 0
    for _ in range(10 * (len(degrees)**2 + len(degrees) + 10)):
        runtime.run()
        c = runtime.snapshot(sample.controller).context
        v = runtime.snapshot(sample.view).context
        if v.view_ticks > confirmed * 2:
            if v.view_ticks != confirmed * 2 + 2:
                raise AssertionError("View не завершил оба tick кадра")
            runtime.send(sample.view, DegreeView.frame_presented)
            confirmed += 1
            continue
        if c.finished:
            break
        if mode is RunMode.STEP:
            runtime.send(sample.view, DegreeView.next_clicked)
        else:
            raise AssertionError("CIAO автоматический режим остановился без draw")
    else:
        raise AssertionError("Превышено число шагов CIAO Runtime")
    runtime.run()
    c = runtime.snapshot(sample.controller).context
    v = runtime.snapshot(sample.view).context
    if not c.finished:
        raise AssertionError("Controller не дошёл до завершения")
    expect_c = expected_ticks(len(degrees), c.rounds, c.completed_edges,
                              c.verdict, c.reason, c.j)
    if c.controller_ticks != expect_c or v.view_ticks != 2 * expect_c:
        raise AssertionError(f"Счётчики CIAO: {(c.controller_ticks, v.view_ticks)}; ожидается {(expect_c, 2 * expect_c)}")
    return Result(c.original, c.verdict, c.reason, tuple(c.edges),
                  tuple(node.key for node in c.lst), c.rounds,
                  c.controller_ticks, v.view_ticks, tuple(runtime.trace))


def main() -> None:
    """Создаёт Runtime и запускает приложение или контрольный пример."""
    for degrees in ((2, 2, 2, 3, 3), (3, 3, 1, 1), (0,), (1, 1, 1), (3, 0)):
        result = run_degree_sequence(degrees)
        print(f"D = {degrees}; verdict={result.verdict}; reason={result.reason}")
        print(f"E = {result.edges}")
        print(f"Controller tick: {result.controller_ticks}; View tick: {result.view_ticks}\n")


if __name__ == "__main__":
    main()
