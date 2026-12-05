"""Сборка CIAO-программы «Слияние: включение»."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    InclusionContext,
    InclusionController,
    InclusionView,
    InclusionViewContext,
)


@dataclass(frozen=True)
class InclusionProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> InclusionProgram:
    """Создаёт Controller, View и их связи согласно отчёту."""

    controller = AutomatonObject(
        "controller",
        InclusionController,
        InclusionContext(),
    )
    view = AutomatonObject("view", InclusionView, InclusionViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, InclusionView.start), (controller, InclusionController.start)),
            Connection(
                (view, InclusionView.ret_comp),
                (controller, InclusionController.ret_comp),
            ),
            Connection((view, InclusionView.reset), (controller, InclusionController.reset)),
            Connection(
                (view, InclusionView.finish_cmd),
                (controller, InclusionController.finish_cmd),
            ),
            Connection((controller, InclusionController.draw), (view, InclusionView.draw)),
            Connection(
                (controller, InclusionController.emit_tick),
                (controller, InclusionController.tick),
            ),
        ),
    )
    return InclusionProgram(program, controller, view)


__all__ = ["InclusionProgram", "build_program"]
