"""Сборка Controller и View в одну программу CIAO."""

from __future__ import annotations
from dataclasses import dataclass
from ciao import AutomatonObject, Connection, Program
from .automatos.controller import ControllerContext, FloydController
from .automatos.view import FloydView, ViewContext


@dataclass(frozen=True, slots=True)
class FloydProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> FloydProgram:
    controller = AutomatonObject("controller", FloydController, ControllerContext())
    view = AutomatonObject("view", FloydView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, FloydView.start_controller), (controller, FloydController.start)),
            Connection((view, FloydView.step_controller), (controller, FloydController.step)),
            Connection((view, FloydView.reset_controller), (controller, FloydController.reset)),
            Connection((view, FloydView.acknowledge), (controller, FloydController.ret_comp)),
            Connection((view, FloydView.schedule_paint), (view, FloydView.paint_tick)),
            Connection((controller, FloydController.send_frame), (view, FloydView.frame_received)),
        ),
    )
    return FloydProgram(program, controller, view)


__all__ = ["FloydProgram", "build_program"]
