"""Исполнение тех же автоматов без Tkinter, с сохранением трассы."""
from __future__ import annotations

from dataclasses import dataclass
from ciao import Runtime, TraceEvent
from .automatos import Controller, View
from .contracts import StartInput, Frame
from .program import build_program


@dataclass(frozen=True)
class CalculationResult:
    frame: Frame
    frames: tuple[Frame, ...]
    trace: tuple[TraceEvent, ...]


def run_calculation(request: StartInput) -> CalculationResult:
    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(lab.view, View.start_clicked, request)
    runtime.run()
    frames = []
    while runtime.snapshot(lab.view).state is View.s_result:
        frames.append(runtime.snapshot(lab.view).context.frame)
        if len(frames) > 100_000:
            raise RuntimeError("Превышен лимит визуальных шагов")
        runtime.send(lab.view, View.next_clicked)
        runtime.run()
    view = runtime.snapshot(lab.view)
    assert view.state is View.completed
    assert runtime.snapshot(lab.controller).state is Controller.completed
    assert runtime.pending_messages == 0
    assert view.context.frame is not None
    frames.append(view.context.frame)
    return CalculationResult(view.context.frame, tuple(frames), runtime.trace)


def main() -> None:
    result = run_calculation(StartInput((5, -2, 5, 0, 3)))
    for frame in result.frames:
        print(frame)
    print("Итог:", result.frame)
    print("Переходов Runtime:", len(result.trace))


if __name__ == "__main__":
    main()
