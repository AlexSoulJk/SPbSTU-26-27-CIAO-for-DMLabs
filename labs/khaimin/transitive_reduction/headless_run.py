from ciao import Runtime

from .automatos.view import TransRedView
from .contracts import StartInput
from .program import build_program
from .ui.window import EXAMPLE_MATRIX, parse_adjacency_matrix


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    adjacency = parse_adjacency_matrix(EXAMPLE_MATRIX)
    runtime.send(sample.view, TransRedView.start_clicked, StartInput(adjacency))
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, TransRedView.next_clicked)
        runtime.run()

    ctx = runtime.snapshot(sample.controller).context
    print("Матрица транзитивной редукции R:")
    for row in ctx.r:
        print(" ".join(str(x) for x in row))
    ticks = sum(
        event.object_name == "controller" and event.operation == "tick"
        for event in runtime.trace
    )
    print(f"Событий tick в Controller: {ticks}")


if __name__ == "__main__":
    main()
