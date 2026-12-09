"""Декларативная сборка: Controller, View и их CIAO-соединения."""
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos import Controller, ControllerContext, View, ViewContext


@dataclass(frozen=True)
class LabProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> LabProgram:
    controller = AutomatonObject("controller", Controller, ControllerContext())
    view = AutomatonObject("view", View, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, View.start), (controller, Controller.start)),
            Connection((controller, Controller.schedule_tick), (controller, Controller.tick)),
            Connection((controller, Controller.draw), (view, View.draw)),
            Connection((controller, Controller.done), (view, View.done)),
            Connection((view, View.schedule_tick), (view, View.tick)),
            Connection((view, View.ret_comp), (controller, Controller.ret_comp)),
        ),
    )
    return LabProgram(program, controller, view)
