"""Единая сборка CIAO-программы алгоритма Дейкстры."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.controller import DijkstraContext, DijkstraController
from .automatos.view import DijkstraView, ViewContext


@dataclass(frozen=True)
class DijkstraProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> DijkstraProgram:
    controller = AutomatonObject("controller", DijkstraController, DijkstraContext())
    view = AutomatonObject("view", DijkstraView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, DijkstraController.next_tick), (controller, DijkstraController.tick)),
            Connection((controller, DijkstraController.draw), (view, DijkstraView.draw)),
            Connection((view, DijkstraView.ret_comp), (controller, DijkstraController.ret_comp)),
            Connection((view, DijkstraView.start), (controller, DijkstraController.start)),
        ),
    )
    return DijkstraProgram(program, controller, view)
