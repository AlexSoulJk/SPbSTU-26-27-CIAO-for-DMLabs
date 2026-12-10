
"""Проверка Bubble Sort без графического интерфейса."""

from ciao import Runtime

from . import CalculationMode, StartInput, build_sample
from .automatos import SortView
from .contracts import SnapshotPhase


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    values = (8, 3, 6, 1, 5, 2)

    runtime.send(
        sample.view,
        SortView.init_clicked,
        StartInput(
            values=values,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    print("Bubble Sort")
    print("Input:", values)
    print("Result:", result.values)
    print("Comparisons:", result.comparisons)
    print("Swaps:", result.swaps)
    print("Ticks:", result.tick_count)
    print("Phase:", result.phase.value)

    assert result.values == list(sorted(values))
    assert result.phase == SnapshotPhase.COMPLETED

    print("\nTest passed!")


if __name__ == "__main__":
    main()
