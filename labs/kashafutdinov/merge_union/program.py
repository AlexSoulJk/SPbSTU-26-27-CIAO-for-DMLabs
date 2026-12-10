"""Сборка CIAO-программы «Слияние: объединение»."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import UnionContext, UnionController, UnionView, UnionViewContext


@dataclass(frozen=True)
class UnionProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> UnionProgram:
    """Создаёт Controller, View и их связи согласно отчёту."""

    controller = AutomatonObject("controller", UnionController, UnionContext())
    view = AutomatonObject("view", UnionView, UnionViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, UnionView.start), (controller, UnionController.start)),
            Connection(
                (view, UnionView.ret_comp),
                (controller, UnionController.ret_comp),
            ),
            Connection((view, UnionView.reset), (controller, UnionController.reset)),
            Connection(
                (view, UnionView.finish_cmd),
                (controller, UnionController.finish_cmd),
            ),
            Connection((controller, UnionController.draw), (view, UnionView.draw)),
            Connection(
                (controller, UnionController.emit_tick),
                (controller, UnionController.tick),
            ),
        ),
    )
    return UnionProgram(program, controller, view)


__all__ = ["UnionProgram", "build_program"]
