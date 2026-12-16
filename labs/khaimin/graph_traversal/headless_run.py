from ciao import Runtime

from .automatos.view import TraversalView
from .contracts import TraversalMode
from .program import build_program
from .ui.window import EXAMPLE_EDGES, parse_graph_input


def _run_mode(mode: TraversalMode) -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    request = parse_graph_input("4", "1", EXAMPLE_EDGES, directed=False, mode=mode)
    runtime.send(sample.view, TraversalView.start_clicked, request)
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, TraversalView.next_clicked)
        runtime.run()

    ctx = runtime.snapshot(sample.controller).context
    ticks = sum(
        event.object_name == "controller" and event.operation == "tick"
        for event in runtime.trace
    )
    print(f"{mode.value}: порядок = {tuple(ctx.order)}, tick = {ticks}")


def main() -> None:
    _run_mode(TraversalMode.BFS)
    _run_mode(TraversalMode.DFS)


if __name__ == "__main__":
    main()
