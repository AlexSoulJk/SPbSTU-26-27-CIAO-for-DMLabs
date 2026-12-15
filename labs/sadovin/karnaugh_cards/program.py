from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import Controller, ControllerContext, ViewContext, View


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> Sample:
    controller = AutomatonObject("controller", Controller, ControllerContext())
    view = AutomatonObject("view", View, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, View.ret_comp), (controller, Controller.ret_comp)),
            Connection((controller, Controller.draw), (view, View.draw)),
            Connection((controller, Controller.emit_tick), (controller, Controller.tick)),            
            Connection((view, View.reset_ctrl), (controller, Controller.reset)),
            )
        )
    return Sample(program, controller, view)


__all__ = ["Sample", "build_program"]
