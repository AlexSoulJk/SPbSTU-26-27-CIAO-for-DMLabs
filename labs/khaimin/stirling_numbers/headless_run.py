from ciao import Runtime

from .automatos.view import StirlingView
from .contracts import StartInput
from .program import build_program


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, StirlingView.start_clicked, StartInput(m=7, n=3))
    runtime.run()
    while runtime.snapshot(sample.view).context.can_continue:
        runtime.send(sample.view, StirlingView.next_clicked)
        runtime.run()

    ctx = runtime.snapshot(sample.controller).context
    ticks = sum(
        event.object_name == "controller" and event.operation == "tick"
        for event in runtime.trace
    )
    print(f"S({ctx.m}, {ctx.n}) = {ctx.res}")
    print(f"Рабочий массив D: {ctx.values}")
    print(f"Событий tick в Controller: {ticks}")


if __name__ == "__main__":
    main()
