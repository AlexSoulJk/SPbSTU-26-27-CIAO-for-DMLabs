
"""Проверка алгоритма Евклида без графического интерфейса."""

from ciao import Runtime

from . import CalculationMode, StartInput, build_sample
from .automatos import EuclideanView
from .contracts import SnapshotPhase


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    a = 252
    b = 105

    runtime.send(
        sample.view,
        EuclideanView.init_clicked,
        StartInput(
            a=a,
            b=b,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )

    runtime.run()

    result = runtime.snapshot(sample.controller)

    print("Euclidean Algorithm")
    print("Input:", a, b)
    print("GCD:", result.a)
    print("Remaining b:", result.b)
    print("Iterations:", result.iterations)
    print("Ticks:", result.tick_count)
    print("Phase:", result.phase.value)

    assert result.a == 21
    assert result.b == 0
    assert result.phase is SnapshotPhase.COMPLETED

    print("\nTest passed!")


if __name__ == "__main__":
    main()
