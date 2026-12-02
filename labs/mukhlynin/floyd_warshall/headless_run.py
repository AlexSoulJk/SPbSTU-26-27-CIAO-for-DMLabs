"""Запуск контрольной матрицы без Tkinter."""

from math import inf

from ciao import Runtime

from .automatos.view import FloydView
from .contracts import StartInput
from .program import build_program


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    weights = ((0, 4, 10), (inf, 0, -2), (inf, inf, 0))
    runtime.send(sample.view, FloydView.start_clicked, StartInput(weights))
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, FloydView.next_clicked)
        runtime.run()
    result = runtime.snapshot(sample.controller).context
    print("T:")
    for row in result.distances:
        print(row)
    print("Π:")
    for row in result.predecessors:
        print(row)
    print("tick:", sum(event.object_name == "controller" and event.operation == "tick" for event in runtime.trace))


if __name__ == "__main__":
    main()
