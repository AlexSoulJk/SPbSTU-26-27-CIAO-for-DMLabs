"""Единая сборка CIAO-программы Алгоритм Краскала."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import KruskalContext, KruskalController, KruskalView, ViewContext


@dataclass(frozen=True)
class KruskalProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> KruskalProgram:
    controller = AutomatonObject("controller", KruskalController, KruskalContext())
    view = AutomatonObject("view", KruskalView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, KruskalController.next_tick), (controller, KruskalController.tick)),
            Connection((controller, KruskalController.draw), (view, KruskalView.draw)),
            Connection((view, KruskalView.ret_comp), (controller, KruskalController.ret_comp)),
            Connection((view, KruskalView.start), (controller, KruskalController.start)),
        ),
    )
    return KruskalProgram(program, controller, view)
