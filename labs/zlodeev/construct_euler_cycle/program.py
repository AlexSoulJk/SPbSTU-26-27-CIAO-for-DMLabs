from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.controller import Controller, ControllerContext
from .automatos.view import View, ViewContext


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_sample() -> Sample:
    controller = AutomatonObject("ctrl", Controller, ControllerContext())
    view = AutomatonObject("view", View, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, Controller.tick_self), (controller, Controller.tick)),
            Connection((controller, Controller.draw), (view, View.draw)),
            Connection((view, View.ret_comp), (controller, Controller.ret_comp)),
        ),
    )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_sample"]