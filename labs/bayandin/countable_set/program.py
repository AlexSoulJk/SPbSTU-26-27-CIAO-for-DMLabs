"""Сборка программы алгоритма перечисления конечных подмножеств N."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import SubsetsContext, SubsetsController, SubsetsView, ViewContext


@dataclass(frozen=True)
class SubsetsProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> SubsetsProgram:
    """Создаёт Controller и View и связывает их командами CIAO."""

    controller = AutomatonObject("controller", SubsetsController, SubsetsContext())
    view = AutomatonObject("view", SubsetsView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, SubsetsView.start), (controller, SubsetsController.start)),
            Connection((view, SubsetsView.tick), (controller, SubsetsController.tick)),
            Connection((view, SubsetsView.reset), (controller, SubsetsController.reset)),
            Connection((view, SubsetsView.finish), (controller, SubsetsController.finish)),
            Connection((controller, SubsetsController.draw), (view, SubsetsView.draw)),
            Connection(
                (view, SubsetsView.draw_completed),
                (controller, SubsetsController.draw_completed),
            ),
        ),
    )
    return SubsetsProgram(program, controller, view)


__all__ = ["SubsetsProgram", "build_program"]