"""Проверка без Tkinter: python -m labs.abdullin.sieve_of_eratosthenes.headless_run."""

from ciao import Runtime

from .automatos.controller import SieveController
from .automatos.view import SieveView
from .contracts import StartInput
from .program import build_program


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, SieveView.start_clicked, StartInput(30))
    runtime.run()
    while runtime.snapshot(sample.controller).state is SieveController.wait:
        runtime.send(sample.view, SieveView.next_clicked)
        runtime.run()
    ctx = runtime.snapshot(sample.controller).context
    ticks = sum(e.object_name == "controller" and e.operation == "tick" for e in runtime.trace)
    print("Primes <= 30:", ctx.primes)
    print("Controller ticks:", ticks)


if __name__ == "__main__":
    main()
