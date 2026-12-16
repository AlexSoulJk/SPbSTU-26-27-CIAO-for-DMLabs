from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import Controller, ControllerContext, MedController, MedContext, ViewContext, View


@dataclass(frozen=True)
class Sample:
    program: Program
    controller: AutomatonObject
    med: AutomatonObject
    view: AutomatonObject


def build_program() -> Sample:
    controller = AutomatonObject("controller", Controller, ControllerContext())
    med = AutomatonObject("med", MedController, MedContext())
    view = AutomatonObject("view", View, ViewContext())
    program = Program(
        objects=(controller, med, view),
        connections=(
            Connection((view, View.ret_comp), (controller, Controller.ret_comp)),
            Connection((controller, Controller.draw), (view, View.draw)),
            Connection((med,MedController.ret_med), (controller, Controller.ret_med)),
            Connection((controller, Controller.med), (med, MedController.med)),
            Connection((controller, Controller.emit_tick), (controller, Controller.tick)),
            Connection((med, MedController.emit_tick), (med, MedController.tick)),
            Connection((controller, Controller.final_draw), (view, View.final_draw)),            
            Connection((view, View.reset_ctrl), (controller, Controller.reset))
            )
        )
    return Sample(program, controller, med, view) 


__all__ = ["Sample", "build_program"]
