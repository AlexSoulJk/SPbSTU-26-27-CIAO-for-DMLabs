"""Единая сборка Controller, View и соединений."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import FloydContext, FloydController
from .automatos.view import FloydView, ViewContext


@dataclass(frozen=True)
class FloydProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> FloydProgram:
    controller = AutomatonObject("controller", FloydController, FloydContext())
    view = AutomatonObject("view", FloydView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, FloydController.next_tick), (controller, FloydController.tick)),
            Connection((controller, FloydController.draw), (view, FloydView.draw)),
            Connection((view, FloydView.start), (controller, FloydController.start)),
            Connection((view, FloydView.ret_comp), (controller, FloydController.ret_comp)),
        ),
    )
    return FloydProgram(program, controller, view)
