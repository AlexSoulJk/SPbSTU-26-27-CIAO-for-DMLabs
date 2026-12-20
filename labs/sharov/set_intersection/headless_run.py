"""Headless-выполнение CIAO-модели пересечения."""

from ciao import Runtime

from .automatos import IntersectionController, IntersectionView
from .contracts import Mode, StartInput
from .program import build_sample


def run(
    a: tuple[int, ...],
    b: tuple[int, ...],
    mode: Mode = Mode.RUN_TO_COMPLETION,
) -> tuple[tuple[int, ...], object]:
    sample = build_sample()
    runtime = Runtime(sample.program)
    request = StartInput(tuple(a), tuple(b), mode)

    runtime.send(sample.view, IntersectionView.init_clicked, request)
    runtime.run()

    while runtime.snapshot(sample.controller).state is IntersectionController.running_step:
        runtime.send(sample.view, IntersectionView.next_clicked)
        runtime.run()

    result = tuple(runtime.snapshot(sample.controller).context.result)
    return result, runtime.trace


def main() -> None:
    examples = (((1, 2, 3), (2, 4)), ((1, 3), (2, 4)), ((), (2,)))
    for a, b in examples:
        result, _ = run(a, b)
        print(f"A={a}, B={b} => intersection={result}")


if __name__ == "__main__":
    main()
