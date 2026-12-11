
"""Сборка программы TreeDelete из CIAO-автоматов."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Controller, ControllerContext
from .automatos.view import TreeDeleteView, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject(
        "controller",
        Controller,
        ControllerContext(),
    )

    view = AutomatonObject(
        "view",
        TreeDeleteView,
        ViewContext(),
    )

    program = Program(
        objects=(controller, view),
        connections=(
            Connection(
                (view, TreeDeleteView.start),
                (controller, Controller.start),
            ),
            Connection(
                (view, TreeDeleteView.ret_comp),
                (controller, Controller.ret_comp),
            ),
            Connection(
                (view, TreeDeleteView.reset),
                (controller, Controller.reset),
            ),
            Connection(
                (controller, Controller.draw),
                (view, TreeDeleteView.draw),
            ),
            Connection(
                (controller, Controller.emit_tick),
                (controller, Controller.tick),
            ),
        ),
    )

    return Sample(
        program=program,
        controller=controller,
        view=view,
    )


__all__ = ["Sample", "build_sample"]
