"""Сборка программы, общей для Tkinter и проверочного запуска."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import TraversalContext, TraversalController
from .automatos.view import TraversalView, ViewContext


@dataclass(frozen=True, slots=True)
class TraversalProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> TraversalProgram:
    controller = AutomatonObject("controller", TraversalController, TraversalContext())
    view = AutomatonObject("view", TraversalView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, TraversalView.start), (controller, TraversalController.start)),
            Connection((controller, TraversalController.next_tick), (controller, TraversalController.tick)),
            Connection((controller, TraversalController.draw), (view, TraversalView.draw)),
            Connection((view, TraversalView.next_tick), (view, TraversalView.tick)),
            Connection((view, TraversalView.ret_comp), (controller, TraversalController.ret_comp)),
            Connection((view, TraversalView.reset), (controller, TraversalController.reset)),
            Connection((controller, TraversalController.reset_completed), (view, TraversalView.reset_completed)),
        ),
    )
    return TraversalProgram(program, controller, view)
