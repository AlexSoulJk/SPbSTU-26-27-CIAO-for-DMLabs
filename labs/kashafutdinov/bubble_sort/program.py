"""Сборка CIAO-программы «Сортировка пузырьком»."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos import BubbleContext, BubbleController, BubbleView, BubbleViewContext


@dataclass(frozen=True)
class BubbleSortProgram:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject


def build_program() -> BubbleSortProgram:
    """Создаёт Controller, View и их связи согласно отчёту."""

    controller = AutomatonObject("controller", BubbleController, BubbleContext())
    view = AutomatonObject("view", BubbleView, BubbleViewContext())
    program = Program(
        objects=(controller, view),
        connections=(
            Connection((view, BubbleView.start), (controller, BubbleController.start)),
            Connection(
                (view, BubbleView.ret_comp),
                (controller, BubbleController.ret_comp),
            ),
            Connection((view, BubbleView.reset), (controller, BubbleController.reset)),
            Connection(
                (view, BubbleView.finish_cmd),
                (controller, BubbleController.finish_cmd),
            ),
            Connection((controller, BubbleController.draw), (view, BubbleView.draw)),
            Connection(
                (controller, BubbleController.emit_tick),
                (controller, BubbleController.tick),
            ),
        ),
    )
    return BubbleSortProgram(program, controller, view)


__all__ = ["BubbleSortProgram", "build_program"]
