from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    ControllerContext,
    SetDifferenceController,
    SetDifferenceView,
    ViewContext,
)

@dataclass(frozen=True)
class SetDifferenceSample:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject

def build_program() -> SetDifferenceSample:
    ctrl = AutomatonObject("ctrl", SetDifferenceController, ControllerContext())
    view = AutomatonObject("view", SetDifferenceView, ViewContext())

    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, SetDifferenceView.start), (ctrl, SetDifferenceController.start)),
            Connection((view, SetDifferenceView.ctrl_tick), (ctrl, SetDifferenceController.tick)),
            Connection((ctrl, SetDifferenceController.draw_step), (view, SetDifferenceView.draw_step)),
            Connection((ctrl, SetDifferenceController.done), (view, SetDifferenceView.done)),
            Connection((view, SetDifferenceView.next_tick), (view, SetDifferenceView.tick)),
            Connection((view, SetDifferenceView.ret_comp), (ctrl, SetDifferenceController.ret_comp)),
        ),
    )
    return SetDifferenceSample(program=program, ctrl=ctrl, view=view)

__all__ = ["SetDifferenceSample", "build_program"]