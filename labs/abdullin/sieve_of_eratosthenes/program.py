"""Единая сборка CIAO-программы Решето Эратосфена."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import SieveContext, SieveController, SieveView, ViewContext


@dataclass(frozen=True)
class SieveProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> SieveProgram:
    controller = AutomatonObject("controller", SieveController, SieveContext())
    view = AutomatonObject("view", SieveView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, SieveController.next_tick), (controller, SieveController.tick)),
            Connection((controller, SieveController.draw), (view, SieveView.draw)),
            Connection((view, SieveView.ret_comp), (controller, SieveController.ret_comp)),
            Connection((view, SieveView.start), (controller, SieveController.start)),
        ),
    )
    return SieveProgram(program, controller, view)
