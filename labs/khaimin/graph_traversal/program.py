from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import TraversalContext, TraversalController
from .automatos.view import TraversalView, ViewContext


@dataclass(frozen=True)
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
            Connection((controller, TraversalController.next_tick), (controller, TraversalController.tick)),
            Connection((controller, TraversalController.draw), (view, TraversalView.draw)),
            Connection((controller, TraversalController.done), (view, TraversalView.done)),
            Connection((view, TraversalView.start), (controller, TraversalController.start)),
            Connection((view, TraversalView.ret_comp), (controller, TraversalController.ret_comp)),
        ),
    )
    return TraversalProgram(program, controller, view)
