"""Прогон BFS и DFS на графе из отчёта, без окна."""

from ciao import Runtime

from .automatos.controller import TraversalController
from .automatos.view import TraversalView
from .contracts import GraphSnapshot, StartInput, TraversalMode
from .program import build_program


def run(request: StartInput) -> tuple[GraphSnapshot, ...]:
    sample = build_program()
    runtime = Runtime(sample.program)
    frames: list[GraphSnapshot] = []
    runtime.send(sample.view, TraversalView.start_clicked, request)
    while True:
        runtime.run()
        frame = runtime.snapshot(sample.view).context.snapshot
        assert frame is not None
        frames.append(frame)
        if runtime.snapshot(sample.controller).state is TraversalController.finish:
            return tuple(frames)
        runtime.send(sample.view, TraversalView.step_clicked)


def main() -> None:
    edges = ((1, 2), (1, 4), (2, 3), (2, 4), (3, 4))
    for mode in TraversalMode:
        frames = run(StartInput(4, edges, 1, mode))
        print(f"{mode.value}: {frames[-1].order}")


if __name__ == "__main__":
    main()
