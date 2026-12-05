"""Проверка без Tkinter: python -m labs.abdullin.bubble_sort.headless_run."""

from ciao import Runtime

from .automatos.controller import BubbleController
from .automatos.view import BubbleView
from .contracts import StartInput
from .program import build_program


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, BubbleView.start_clicked, StartInput((7, 3, 9, 1, 5, 2, 8, 4)))
    runtime.run()
    while runtime.snapshot(sample.controller).state is BubbleController.wait:
        runtime.send(sample.view, BubbleView.next_clicked)
        runtime.run()
    ctx = runtime.snapshot(sample.controller).context
    ticks = sum(e.object_name == "controller" and e.operation == "tick" for e in runtime.trace)
    print("Sorted:", ctx.values)
    print("Controller ticks:", ticks)


if __name__ == "__main__":
    main()
