"""Консольный прогон алгоритма вычисления номера кортежа."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import Runtime

from labs.greshnyaev.tuple_number import StartInput, build_sample
from labs.greshnyaev.tuple_number.automatos import TupleNumberView
from labs.greshnyaev.tuple_number.contracts import CalculationMode


def run(
    bits: tuple[int, ...],
    *,
    mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION,
) -> int:
    """Выполняет программу и возвращает номер d булева кортежа."""

    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, TupleNumberView.start_clicked, StartInput(bits, mode))
    runtime.run()
    context = runtime.snapshot(sample.controller).context
    print(
        f"x={''.join(map(str, bits))}: d={context.value}; "
        f"tick Controller={context.tick_count}; "
        f"состояние={runtime.snapshot(sample.controller).state.name}"
    )
    return context.value


def main() -> None:
    for bits in ((0,), (1, 0, 1, 1), (1, 1, 1, 1, 1, 1, 1, 1)):
        run(bits)


if __name__ == "__main__":
    main()


__all__ = ["run", "main"]
