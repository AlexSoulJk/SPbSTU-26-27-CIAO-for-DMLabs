"""Headless-запуск сортировки пузырьком без GUI."""

from __future__ import annotations

from collections.abc import Sequence

from ciao import Runtime

from . import BubbleController, BubbleView, CalculationMode, StartInput
from .program import build_sample


def run_bubble_sort(
    values: Sequence[int],
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> tuple[int, ...]:
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        BubbleView.init_clicked,
        StartInput(tuple(values), mode),
    )
    runtime.run()

    while runtime.snapshot(sample.controller).state is BubbleController.running_step:
        runtime.send(sample.view, BubbleView.next_clicked)
        runtime.run()

    return tuple(runtime.snapshot(sample.controller).values)


def main() -> None:
    for arr in ((), (42,), (5, 1, 4, 2, 8)):
        sorted_arr = run_bubble_sort(arr)
        print(f"Исходный: {list(arr)} -> Отсортированный: {list(sorted_arr)}")


if __name__ == "__main__":
    main()
