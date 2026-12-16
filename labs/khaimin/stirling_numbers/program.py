from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import StirlingContext, StirlingController
from .automatos.view import StirlingView, ViewContext


@dataclass(frozen=True)
class StirlingProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> StirlingProgram:
    controller = AutomatonObject("controller", StirlingController, StirlingContext())
    view = AutomatonObject("view", StirlingView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, StirlingController.next_tick), (controller, StirlingController.tick)),
            Connection((controller, StirlingController.draw), (view, StirlingView.draw)),
            Connection((controller, StirlingController.done), (view, StirlingView.done)),
            Connection((view, StirlingView.start), (controller, StirlingController.start)),
            Connection((view, StirlingView.ret_comp), (controller, StirlingController.ret_comp)),
        ),
    )
    return StirlingProgram(program, controller, view)
