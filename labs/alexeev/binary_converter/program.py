from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import BinaryController, BinaryView, ControllerContext, ViewContext


@dataclass(frozen=True)
class BinarySample:
    program: Program
    ctrl: AutomatonObject
    view: AutomatonObject


def build_program() -> BinarySample:
    ctrl = AutomatonObject("ctrl", BinaryController, ControllerContext())
    view = AutomatonObject("view", BinaryView, ViewContext())

    program = Program(
        objects=(ctrl, view),
        connections=(
            Connection((view, BinaryView.start), (ctrl, BinaryController.start)),
            Connection((view, BinaryView.ctrl_tick), (ctrl, BinaryController.tick)),
            Connection((ctrl, BinaryController.draw), (view, BinaryView.draw)),
            Connection((ctrl, BinaryController.done), (view, BinaryView.done)),
            Connection((view, BinaryView.next_tick), (view, BinaryView.tick)),
            Connection((view, BinaryView.ret_comp), (ctrl, BinaryController.ret_comp)),
        ),
    )
    return BinarySample(program=program, ctrl=ctrl, view=view)


__all__ = ["BinarySample", "build_program"]