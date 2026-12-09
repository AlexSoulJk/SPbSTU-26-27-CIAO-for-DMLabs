"""Запускает те же Controller и View без графического окна."""

from ciao import Runtime

from .automatos.view import View
from .contracts import PrimSnapshot, StartInput, format_weight
from .parsing import EXAMPLE_MATRIX, parse_input
from .program import build_program


def run_prim(request: StartInput) -> tuple[PrimSnapshot, ...]:
    sample = build_program()
    runtime = Runtime(sample.program)
    frames: list[PrimSnapshot] = []

    def capture(snapshot: PrimSnapshot) -> None:
        frames.append(snapshot)

    runtime.bind_external((sample.view, View.busy), lambda: None)
    runtime.bind_external((sample.view, View.show_graph), lambda snapshot: None)
    runtime.bind_external((sample.view, View.show_labels), capture)
    runtime.send(sample.view, View.start_clicked, request)
    runtime.run()
    while not frames[-1].finished:
        runtime.send(sample.view, View.advance_clicked)
        runtime.run()
    return tuple(frames)


def main() -> None:
    frames = run_prim(parse_input(EXAMPLE_MATRIX, "1"))
    for frame in frames:
        print(f"Шаг {frame.step}: рёбра {frame.edges}, вес {format_weight(frame.total)}")


if __name__ == "__main__":
    main()
