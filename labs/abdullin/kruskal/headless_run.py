"""Проверка без Tkinter: python -m labs.abdullin.kruskal.headless_run."""

from ciao import Runtime

from .automatos.controller import KruskalController
from .automatos.view import KruskalView
from .contracts import Edge, StartInput
from .program import build_program


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    edges = (
        Edge(1, 2, 1),
        Edge(2, 3, 2),
        Edge(1, 3, 3),
        Edge(3, 4, 4),
        Edge(1, 4, 5),
    )
    runtime.send(sample.view, KruskalView.start_clicked, StartInput(4, edges))
    runtime.run()
    while runtime.snapshot(sample.controller).state is KruskalController.wait:
        runtime.send(sample.view, KruskalView.next_clicked)
        runtime.run()
    ctx = runtime.snapshot(sample.controller).context
    ticks = sum(e.object_name == "controller" and e.operation == "tick" for e in runtime.trace)
    mst = [ctx.edges[idx] for idx in ctx.mst_indices]
    print("MST edges:", mst)
    print("Total weight:", ctx.total_weight)
    print("Controller ticks:", ticks)


if __name__ == "__main__":
    main()
