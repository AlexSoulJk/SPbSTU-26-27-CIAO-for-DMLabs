"""Headless-запуск построения двоичного кода числа без GUI."""

from __future__ import annotations

from ciao import Runtime

from . import BinaryController, BinaryView, CalculationMode, StartInput
from .program import build_sample


def run_binary_code(
    number: int,
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> str:
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        BinaryView.init_clicked,
        StartInput(number, mode),
    )
    runtime.run()

    while runtime.snapshot(sample.controller).state is BinaryController.running_step:
        runtime.send(sample.view, BinaryView.next_clicked)
        runtime.run()

    bits = runtime.snapshot(sample.controller).bits
    return "".join(map(str, bits))


def main() -> None:
    for num in (0, 1, 13, 25, 42):
        print(f"{num}_10 -> {run_binary_code(num)}_2")


if __name__ == "__main__":
    main()
