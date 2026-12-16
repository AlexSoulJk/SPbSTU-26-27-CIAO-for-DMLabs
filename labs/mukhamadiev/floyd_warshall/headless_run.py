"""Запуск алгоритма через CIAO Runtime без графического окна."""

from __future__ import annotations
from dataclasses import dataclass
from ciao import Runtime
from .automatos.view import FloydView
from .contracts import CalculationMode, FloydFrame, FramePhase, Matrix, StartRequest
from .model import DEFAULT_MATRIX, parse_matrix
from .program import build_program


@dataclass(frozen=True, slots=True)
class HeadlessResult:
    frame: FloydFrame
    trace_length: int


def run_headless(weights: Matrix) -> HeadlessResult:
    """Выполняет тот же сценарий View/Controller, что и графическое окно."""

    sample = build_program()
    runtime = Runtime(sample.program)
    request = StartRequest(weights, CalculationMode.STEP_BY_STEP)

    runtime.send(sample.view, FloydView.start_clicked, request)
    runtime.run(max_steps=None)
    view_context = runtime.snapshot(sample.view).context
    frame = view_context.latest_frame

    while frame is not None and not frame.phase.terminal:
        runtime.send(sample.view, FloydView.step_clicked)
        runtime.run(max_steps=None)
        view_context = runtime.snapshot(sample.view).context
        frame = view_context.latest_frame

    if frame is None:
        raise RuntimeError("View не получил ни одного кадра от Controller.")
    if frame.phase is FramePhase.RESET:
        raise RuntimeError("Вычисление неожиданно завершилось сбросом.")

    return HeadlessResult(frame=frame, trace_length=len(runtime.trace))


def main() -> None:
    weights = parse_matrix(DEFAULT_MATRIX)
    result = run_headless(weights)
    print("Матрица кратчайших расстояний D:")
    for row in result.frame.distances:
        print(" ".join("∞" if value is None else str(value) for value in row))
    print("Матрица предшественников Π (номера вершин с 1):")
    for row in result.frame.predecessors:
        print(" ".join("-" if value is None else str(value + 1) for value in row))
    if result.frame.negative_vertices:
        vertices = ", ".join(str(vertex + 1) for vertex in result.frame.negative_vertices)
        print(f"Отрицательный цикл: вершины {vertices}")
    else:
        print("Отрицательных циклов не обнаружено.")
    print(f"Проверок: {result.frame.checks_done}, событий Runtime: {result.trace_length}")


if __name__ == "__main__":
    main()
