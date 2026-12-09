"""Сборка автоматов и их внутренних соединений."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import FloydContext, FloydController
from .automatos.view import DisplayContext, FloydView


@dataclass(frozen=True, slots=True)
class FloydProgram:
    program: Program
    view: AutomatonObject


def build_program() -> FloydProgram:
    controller = AutomatonObject("controller", FloydController, FloydContext())
    view = AutomatonObject("view", FloydView, DisplayContext())
    return FloydProgram(Program(
        objects=(controller, view),
        connections=(
            Connection((view, FloydView.start), (controller, FloydController.start)),
            Connection((view, FloydView.step), (controller, FloydController.step)),
            Connection((view, FloydView.reset), (controller, FloydController.reset)),
            Connection((controller, FloydController.next_tick), (controller, FloydController.tick)),
            Connection((controller, FloydController.draw), (view, FloydView.draw)),
            Connection((view, FloydView.schedule_tick), (view, FloydView.tick)),
            Connection((view, FloydView.ret_comp), (controller, FloydController.ret_comp)),
        ),
    ), view)
