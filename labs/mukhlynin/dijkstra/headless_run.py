"""Проверка программы без Tkinter: python -m labs.mukhlynin.dijkstra.headless_run."""

from math import inf

from ciao import Runtime

from .automatos.controller import DijkstraController
from .automatos.view import DijkstraView
from .contracts import StartInput
from .program import build_program


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    weights = (
        (inf, 4, 2, inf, inf),
        (4, inf, 1, 5, inf),
        (2, 1, inf, 8, 10),
        (inf, 5, 8, inf, 2),
        (inf, inf, 10, 2, inf),
    )
    runtime.send(sample.view, DijkstraView.start_clicked, StartInput(weights, 1))
    runtime.run()
    while runtime.snapshot(sample.controller).state is DijkstraController.wait:
        runtime.send(sample.view, DijkstraView.next_clicked)
        runtime.run()
    result = runtime.snapshot(sample.controller).context
    print("T:", result.distances)
    print("Pi:", result.predecessors)
    print("tick:", sum(event.object_name == "controller" and event.operation == "tick" for event in runtime.trace))


if __name__ == "__main__":
    main()
