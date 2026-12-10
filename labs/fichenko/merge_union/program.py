"""Сборка программы «Слияние: объединение»: объекты и соединения."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import Controller, ControllerContext, MergeView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    """Создаёт Controller и View со связями из текстовой нотации отчёта."""

    controller = AutomatonObject("controller", Controller, ControllerContext())
    view = AutomatonObject("view", MergeView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, MergeView.start), (controller, Controller.start)),
            Connection(
                (view, MergeView.ret_comp), (controller, Controller.ret_comp)
            ),
            Connection((view, MergeView.reset), (controller, Controller.reset)),
            Connection((controller, Controller.draw), (view, MergeView.draw)),
            Connection(
                (controller, Controller.emit_tick), (controller, Controller.tick)
            ),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]
