from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import TransRedContext, TransRedController
from .automatos.view import TransRedView, ViewContext


@dataclass(frozen=True)
class TransRedProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> TransRedProgram:
    controller = AutomatonObject("controller", TransRedController, TransRedContext())
    view = AutomatonObject("view", TransRedView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, TransRedController.next_tick), (controller, TransRedController.tick)),
            Connection((controller, TransRedController.draw), (view, TransRedView.draw)),
            Connection((controller, TransRedController.done), (view, TransRedView.done)),
            Connection((view, TransRedView.start), (controller, TransRedController.start)),
            Connection((view, TransRedView.ret_comp), (controller, TransRedController.ret_comp)),
        ),
    )
    return TransRedProgram(program, controller, view)
