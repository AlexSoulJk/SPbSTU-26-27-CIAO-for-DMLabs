"""Консольный прогон алгоритма построения двоичного кода через Runtime."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import Runtime

from labs.greshnyaev.binary_code import StartInput, build_sample
from labs.greshnyaev.binary_code.automatos import BinaryCodeView
from labs.greshnyaev.binary_code.contracts import CalculationMode


def run(number: int, *, mode: CalculationMode = CalculationMode.RUN_TO_COMPLETION) -> str:
    """Выполняет программу и возвращает двоичную запись числа."""

    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(sample.view, BinaryCodeView.start_clicked, StartInput(number, mode))
    runtime.run()
    snapshot = runtime.snapshot(sample.controller)
    result = tuple(snapshot.context.bits)  # type: ignore[attr-defined]
    code = "0" if not result else "".join(str(bit) for bit in reversed(result))
    print(
        f"N={number}: {code}₂; tick Controller={snapshot.context.tick_count}; "
        f"состояние={snapshot.state.name}"
    )
    return code


def main() -> None:
    for number in (0, 1, 6, 13, 255):
        run(number)


if __name__ == "__main__":
    main()


__all__ = ["run", "main"]
