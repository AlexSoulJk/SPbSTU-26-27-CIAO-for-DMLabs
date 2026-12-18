"""Headless-запуск алгоритма Евклида без GUI."""

from __future__ import annotations

from ciao import Runtime

from . import CalculationMode, EuclidController, EuclidView, StartInput
from .program import build_sample


def run_euclidean(
    a: int,
    b: int,
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> int:
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        EuclidView.init_clicked,
        StartInput(a, b, mode),
    )
    runtime.run()

    while runtime.snapshot(sample.controller).state is EuclidController.running_step:
        runtime.send(sample.view, EuclidView.next_clicked)
        runtime.run()

    gcd = runtime.snapshot(sample.controller).gcd
    return 0 if gcd is None else gcd


def main() -> None:
    for a, b in ((48, 18), (1071, 462), (0, 15)):
        print(f"НОД({a}, {b}) = {run_euclidean(a, b)}")


if __name__ == "__main__":
    main()
