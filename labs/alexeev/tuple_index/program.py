from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import (
    ControllerContext,
    TupleIndexController,
    TupleIndexView,
    ViewContext,
)

@dataclass(frozen=True)
class TupleIndexSample:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject

def build_program() -> TupleIndexSample:
    ctrl = AutomatonObject("ctrl", TupleIndexController, ControllerContext())
    view = AutomatonObject("view", TupleIndexView, ViewContext())

    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, TupleIndexView.start), (ctrl, TupleIndexController.start)),
            Connection((view, TupleIndexView.ctrl_tick), (ctrl, TupleIndexController.tick)),
            Connection((ctrl, TupleIndexController.draw), (view, TupleIndexView.draw)),
            Connection((ctrl, TupleIndexController.done), (view, TupleIndexView.done)),
            Connection((view, TupleIndexView.next_tick), (view, TupleIndexView.tick)),
            Connection((view, TupleIndexView.ret_comp), (ctrl, TupleIndexController.ret_comp)),
        ),
    )
    return TupleIndexSample(program=program, ctrl=ctrl, view=view)

__all__ = ["TupleIndexSample", "build_program"]