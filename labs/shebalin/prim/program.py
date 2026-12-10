"""Объекты Controller и View и их соединения CIAO."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import Controller, ControllerContext
from .automatos.view import View, ViewContext


@dataclass(frozen=True, slots=True)
class PrimProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> PrimProgram:
    controller = AutomatonObject("controller", Controller, ControllerContext())
    view = AutomatonObject("view", View, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, View.start), (controller, Controller.start)),
            Connection((view, View.advance), (controller, Controller.advance)),
            Connection((view, View.reset), (controller, Controller.reset)),
            Connection((controller, Controller.emit_tick), (controller, Controller.tick)),
            Connection((controller, Controller.draw), (view, View.draw)),
            Connection((view, View.emit_tick), (view, View.tick)),
            Connection((view, View.ret_comp), (controller, Controller.ret_comp)),
            Connection((controller, Controller.clear), (view, View.clear)),
        ),
    )
    return PrimProgram(program, controller, view)
