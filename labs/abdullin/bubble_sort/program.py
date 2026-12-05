"""Единая сборка CIAO-программы Сортировка пузырьком."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import BubbleContext, BubbleController, BubbleView, ViewContext


@dataclass(frozen=True)
class BubbleProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> BubbleProgram:
    controller = AutomatonObject("controller", BubbleController, BubbleContext())
    view = AutomatonObject("view", BubbleView, ViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((controller, BubbleController.next_tick), (controller, BubbleController.tick)),
            Connection((controller, BubbleController.draw), (view, BubbleView.draw)),
            Connection((view, BubbleView.ret_comp), (controller, BubbleController.ret_comp)),
            Connection((view, BubbleView.start), (controller, BubbleController.start)),
        ),
    )
    return BubbleProgram(program, controller, view)
